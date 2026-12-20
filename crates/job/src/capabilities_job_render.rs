//! Job render capability: render a queued job via `effectcraft-cli`.
//!
//! Implements `IJobRenderProtocol` for the Job feature. Two render formats
//! are supported: `mp4` (single H.264 file) and `png-sequence` (PNG frame
//! sequence under `<work_dir>/frames/`).

use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use crate::contract_job_protocol::IJobRenderProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_vo::{
    JobConfigVO, JobErrorDetailVO, JobId, JobProgressVO, JobRegistry, JobRunVO, JobStatusVO,
    OutputPathVO, RenderFormatVO,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that renders a queued job's EffectCraft project to MP4 or a
/// PNG frame sequence.
#[derive(Debug, Default, Clone)]
pub struct CapabilitiesJobRender {
    video_format: Option<String>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobRenderProtocol for CapabilitiesJobRender {
    /// Render the queued job identified by `job_id` using `effectcraft-cli`
    /// with an optional format override (`"mp4"` or `"png-sequence"`), falling
    /// back to the configured `video_format` when `format` is `None`.
    fn render_job(
        &self,
        registry: &JobRegistry,
        job_id: JobId,
        format: Option<&str>,
    ) -> Result<JobRunVO, JobError> {
        self.render_with_executable(registry, job_id, "effectcraft-cli", format)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesJobRender {
    /// Construct the capability with default settings (`mp4`).
    #[must_use]
    pub const fn new() -> Self {
        Self { video_format: None }
    }

    /// Construct the capability from a [`JobConfigVO`].
    #[must_use]
    pub fn with_config(config: &JobConfigVO) -> Self {
        Self {
            video_format: config.video_format.clone(),
        }
    }

    /// Render the queued job identified by `job_id` using the given CLI
    /// executable and optional format override.
    ///
    /// The format is resolved as `format` -> `self.video_format` -> `mp4`
    /// and validated before the job leaves `Queued`, so an unsupported
    /// format is retryable (the job stays `Queued`).
    ///
    /// Exposed as a test seam for integration tests substituting a fake CLI binary.
    #[doc(hidden)]
    pub fn render_with_executable(
        &self,
        registry: &JobRegistry,
        job_id: JobId,
        executable: &str,
        format: Option<&str>,
    ) -> Result<JobRunVO, JobError> {
        let run = registry
            .get(&job_id)
            .ok_or_else(|| JobError::not_found(job_id.to_string()))?;

        if run.status != JobStatusVO::Queued {
            return Err(JobError::invalid_operation(format!(
                "job '{job_id}' is in '{}' state; render_job requires a queued job",
                run.status.label()
            )));
        }

        let raw_format = format.or(self.video_format.as_deref()).unwrap_or("mp4");
        let render_format = RenderFormatVO::parse(raw_format)?;

        let output_path = Path::new(&run.output_path.0);
        let work_dir = output_path
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or_else(|| Path::new("."));
        let ecproj_path = work_dir.join("psd-timelapse.ecproj");

        if !ecproj_path.is_file() {
            return Err(JobError::invalid_operation(format!(
                "input .ecproj not found: {} (run scene preparation first to generate psd-timelapse.ecproj)",
                ecproj_path.display()
            )));
        }

        // Resolve the effective `--out` argument and the path to report back.
        let stem = input_stem(Path::new(&run.input_path.0));
        let (out_arg, frames_dir): (PathBuf, Option<PathBuf>) =
            if render_format == RenderFormatVO::PngSequence {
                let frames_dir = work_dir.join("frames");
                (frames_dir.join(format!("{stem}.png")), Some(frames_dir))
            } else {
                (work_dir.join(format!("{stem}.mp4")), None)
            };

        let rendering_progress = JobProgressVO::new(
            job_id,
            "rendering",
            10,
            format!("rendering {} via effectcraft-cli", render_format.label()),
        );
        if let Err(actual) = registry.try_transition_from_queued(&job_id, rendering_progress) {
            return match actual {
                None => Err(JobError::not_found(job_id.to_string())),
                Some(status) => Err(JobError::invalid_operation(format!(
                    "job '{job_id}' is in '{}' state; render_job requires a queued job",
                    status.label()
                ))),
            };
        }

        // PNG sequences must be written under a dedicated frames directory;
        // create it before invoking the encoder (post-claim, so a failure
        // is recorded as `Failed`, not silently retried).
        if let Some(frames_dir) = &frames_dir
            && let Err(err) = std::fs::create_dir_all(frames_dir)
        {
            let job_err = JobError::new(format!(
                "failed to create frames directory {}: {err}",
                frames_dir.display()
            ));
            self.mark_failed(registry, job_id, &job_err);
            return Err(job_err);
        }

        match self.invoke_effectcraft_render(&ecproj_path, &out_arg, render_format, executable) {
            Ok(()) => {
                let completion_output = frames_dir
                    .as_ref()
                    .map(|dir| OutputPathVO(dir.to_string_lossy().into_owned()));
                registry.update_progress(
                    &job_id,
                    JobStatusVO::Completed,
                    JobProgressVO::new(job_id, "rendered", 100, "render complete"),
                    None,
                    completion_output,
                );
                registry
                    .get(&job_id)
                    .ok_or_else(|| JobError::new("job vanished during render".to_owned()))
            }
            Err(err) => {
                self.mark_failed(registry, job_id, &err);
                Err(err)
            }
        }
    }

    /// Record a `Failed` status and progress snapshot for the job.
    fn mark_failed(&self, registry: &JobRegistry, job_id: JobId, err: &JobError) {
        let err_msg = err.to_string();
        registry.update_progress(
            &job_id,
            JobStatusVO::Failed,
            JobProgressVO::new(job_id, "failed", 0, &err_msg),
            Some(JobErrorDetailVO::new(err_msg)),
            None,
        );
    }

    fn invoke_effectcraft_render(
        &self,
        ecproj_path: &Path,
        out_arg: &Path,
        render_format: RenderFormatVO,
        executable: &str,
    ) -> Result<(), JobError> {
        let output = Command::new(executable)
            .arg("--project")
            .arg(ecproj_path)
            .arg("render")
            .arg("--out")
            .arg(out_arg)
            .arg("--format")
            .arg(render_format.effectcraft_format())
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .output()
            .map_err(|err| {
                if err.kind() == std::io::ErrorKind::NotFound {
                    JobError::new(format!(
                        "{executable} not found on PATH: install EffectCraft CLI or add it to PATH ({err})"
                    ))
                } else {
                    JobError::new(format!("failed to spawn {executable}: {err}"))
                }
            })?;

        if !output.status.success() {
            let stderr = String::from_utf8_lossy(&output.stderr);
            let detail = stderr.trim();
            let msg = if detail.is_empty() {
                format!("{executable} render exited with status {}", output.status)
            } else {
                format!("{executable} render failed ({}): {detail}", output.status)
            };
            return Err(JobError::new(msg));
        }

        Ok(())
    }
}

/// File stem of the input path (falls back to `"untitled"`).
fn input_stem(input_path: &Path) -> &str {
    input_path
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("untitled")
}
