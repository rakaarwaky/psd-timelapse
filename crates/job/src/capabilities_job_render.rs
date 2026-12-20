//! Job render capability: render a queued job to MP4 via `effectcraft-cli`.
//!
//! Implements `IJobRenderProtocol` for the Job feature.
//!
//! Note: No production CLI caller invokes this capability yet; `crates/cli`
//! should expose a `render` verb as a follow-up.

use std::path::Path;
use std::process::{Command, Stdio};

use crate::contract_job_protocol::IJobRenderProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_vo::{
    JobConfigVO, JobErrorDetailVO, JobId, JobProgressVO, JobRegistry, JobRunVO, JobStatusVO,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that renders a queued job's EffectCraft project to MP4.
#[derive(Debug, Default, Clone)]
pub struct CapabilitiesJobRender {
    video_format: Option<String>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobRenderProtocol for CapabilitiesJobRender {
    /// Render the queued job identified by `job_id` using `effectcraft-cli`.
    ///
    /// Loads the job from `registry`, verifies its `.ecproj` input exists,
    /// invokes `effectcraft-cli --project <ecproj> render --out <output_path> --format <format>`,
    /// and updates the job's status and progress in the registry.
    fn render_job(&self, registry: &JobRegistry, job_id: JobId) -> Result<JobRunVO, JobError> {
        self.render_with_executable(registry, job_id, "effectcraft-cli")
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesJobRender {
    /// Construct the capability with default settings (`h264`).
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

    /// Render the queued job identified by `job_id` using the given CLI executable.
    ///
    /// Exposed as a test seam for integration tests substituting a fake CLI binary.
    #[doc(hidden)]
    pub fn render_with_executable(
        &self,
        registry: &JobRegistry,
        job_id: JobId,
        executable: &str,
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

        let rendering_progress =
            JobProgressVO::new(job_id, "rendering", 10, "rendering MP4 via effectcraft-cli");
        if let Err(actual) = registry.try_transition_from_queued(&job_id, rendering_progress) {
            return match actual {
                None => Err(JobError::not_found(job_id.to_string())),
                Some(status) => Err(JobError::invalid_operation(format!(
                    "job '{job_id}' is in '{}' state; render_job requires a queued job",
                    status.label()
                ))),
            };
        }

        match self.invoke_effectcraft_render(&ecproj_path, output_path, executable) {
            Ok(()) => {
                registry.update_progress(
                    &job_id,
                    JobStatusVO::Completed,
                    JobProgressVO::new(job_id, "rendered", 100, "render complete"),
                    None,
                );
                registry
                    .get(&job_id)
                    .ok_or_else(|| JobError::new("job vanished during render".to_owned()))
            }
            Err(err) => {
                let err_msg = err.to_string();
                registry.update_progress(
                    &job_id,
                    JobStatusVO::Failed,
                    JobProgressVO::new(job_id, "failed", 0, &err_msg),
                    Some(JobErrorDetailVO::new(err_msg)),
                );
                Err(err)
            }
        }
    }

    fn invoke_effectcraft_render(
        &self,
        ecproj_path: &Path,
        output_path: &Path,
        executable: &str,
    ) -> Result<(), JobError> {
        let format = self.video_format.as_deref().unwrap_or("h264");
        let output = Command::new(executable)
            .arg("--project")
            .arg(ecproj_path)
            .arg("render")
            .arg("--out")
            .arg(output_path)
            .arg("--format")
            .arg(format)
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
