//! Job render capability: render a queued job via `effectcraft-cli`.
//!
//! Implements `IJobRenderProtocol` for the Job feature. Two render formats
//! are supported: `mp4` (single H.264 file) and `png-sequence` (PNG frame
//! sequence under `<work_dir>/frames/`).

use std::io::BufReader;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::Duration;

use psd_compositor::taxonomy_compositor_constant::ECPROJ_FILE_NAME;
use signal_hook::SigId;

use crate::contract_job_protocol::IJobRegistryProtocol;
use crate::contract_job_protocol::IJobRenderProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_vo::{
    JobConfigVO, JobErrorDetailVO, JobId, JobProgressVO, JobRunVO, JobStatusVO, OutputPathVO,
    RenderFormatVO,
};
use crate::utility_job_persistence as persistence;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that renders a queued job's EffectCraft project to MP4 or a
/// PNG frame sequence.
#[derive(Debug, Default, Clone)]
pub struct CapabilitiesJobRender {
    video_format: Option<String>,
    persist: bool,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobRenderProtocol for CapabilitiesJobRender {
    /// Render the queued job identified by `job_id` using `effectcraft-cli`
    /// with an optional format override (`"mp4"` or `"png-sequence"`), falling
    /// back to the configured `video_format` when `format` is `None`.
    ///
    /// When `frame` is `Some(n)`, only frame `n` is rendered as a PNG image,
    /// forcing PNG format regardless of `format` or `video_format`.
    fn render_job(
        &self,
        registry: &dyn IJobRegistryProtocol,
        job_id: JobId,
        format: Option<&str>,
        frame: Option<u32>,
    ) -> Result<JobRunVO, JobError> {
        self.render_with_executable(registry, job_id, "effectcraft-cli", format, frame)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesJobRender {
    /// Construct the capability with default settings (`mp4`).
    #[must_use]
    pub const fn new() -> Self {
        Self {
            video_format: None,
            persist: false,
        }
    }

    /// Construct the capability from a [`JobConfigVO`].
    #[must_use]
    pub fn with_config(config: &JobConfigVO) -> Self {
        Self {
            video_format: config.video_format.clone(),
            persist: false,
        }
    }

    /// Enable or disable intermediate registry persistence during render.
    #[must_use]
    pub const fn with_persistence(mut self, persist: bool) -> Self {
        self.persist = persist;
        self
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
        registry: &dyn IJobRegistryProtocol,
        job_id: JobId,
        executable: &str,
        format: Option<&str>,
        frame: Option<u32>,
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

        // A single-frame render (`--frame N`) is a PNG image: force the
        // PNG sequence format regardless of the requested/configured format.
        let raw_format = if frame.is_some() {
            "png-sequence"
        } else {
            format.or(self.video_format.as_deref()).unwrap_or("mp4")
        };
        let render_format = RenderFormatVO::parse(raw_format)?;

        let output_path = Path::new(&run.output_path.0);
        let work_dir = output_path
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or_else(|| Path::new("."));
        let ecproj_path = work_dir.join(ECPROJ_FILE_NAME);

        if !ecproj_path.is_file() {
            return Err(JobError::invalid_operation(format!(
                "input .ecproj not found: {} (it is auto-generated when missing; if it could not be generated, run `psd-timelapse debug compositor <input.psd>` to produce one, or verify `effectcraft-cli` is on PATH)",
                ecproj_path.display(),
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
        if self.persist {
            persistence::save_job_record(registry.get(&job_id));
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

        match self.invoke_effectcraft_render(&RenderInvocation {
            registry,
            job_id,
            ecproj_path: &ecproj_path,
            out_arg: &out_arg,
            render_format: &render_format,
            frame,
            executable,
        }) {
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
                if self.persist {
                    persistence::save_job_record(registry.get(&job_id));
                }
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
    ///
    /// The last-known progress percent is preserved so a render interrupted
    /// at ~65% is not reported back as 0% by `job status` (issue #677).
    fn mark_failed(&self, registry: &dyn IJobRegistryProtocol, job_id: JobId, err: &JobError) {
        let err_msg = err.to_string();
        let last_percent = registry
            .get(&job_id)
            .and_then(|run| run.progress)
            .map(|progress| progress.percent)
            .unwrap_or(0);
        registry.update_progress(
            &job_id,
            JobStatusVO::Failed,
            JobProgressVO::new(job_id, "failed", last_percent, &err_msg),
            Some(JobErrorDetailVO::new(err_msg)),
            None,
        );
        if self.persist {
            persistence::save_job_record(registry.get(&job_id));
        }
    }

    fn invoke_effectcraft_render(&self, invocation: &RenderInvocation) -> Result<(), JobError> {
        let registry = invocation.registry;
        let job_id = invocation.job_id;
        let ecproj_path = invocation.ecproj_path;
        let out_arg = invocation.out_arg;
        let render_format = invocation.render_format;
        let frame = invocation.frame;
        let executable = invocation.executable;

        let interrupted = Arc::new(AtomicBool::new(false));
        let _signal_guard = SignalGuard::register(Arc::clone(&interrupted));

        if interrupted.load(Ordering::SeqCst) {
            return Err(JobError::new("render interrupted by signal".to_owned()));
        }

        let mut cmd = Command::new(executable);
        cmd.arg("--project")
            .arg(ecproj_path)
            .arg("render")
            .arg("--out")
            .arg(out_arg)
            .arg("--format")
            .arg(render_format.effectcraft_format());
        // A single-frame render limits the encoder to just frame `n`.
        if let Some(n) = frame {
            cmd.arg("--start")
                .arg(n.to_string())
                .arg("--end")
                .arg(n.to_string());
        }
        cmd.arg("--progress");

        let mut child = psd_compositor::utility_effectcraft_spawn::spawn_effectcraft(
            cmd.stdin(Stdio::null())
                .stdout(Stdio::null())
                .stderr(Stdio::piped()),
        )
        .map_err(|err| {
            if err.kind() == std::io::ErrorKind::NotFound {
                if executable == psd_compositor::utility_effectcraft_spawn::EFFECTCRAFT_CLI {
                    JobError::new(err.to_string())
                } else {
                    JobError::new(format!("{executable} not found on PATH: {err}"))
                }
            } else {
                JobError::new(format!("failed to spawn {executable}: {err}"))
            }
        })?;
        let stderr = child.stderr.take();
        let persist = self.persist;

        let (status, stderr_lines) = std::thread::scope(|scope| {
            let stderr_handle = scope.spawn(move || {
                let mut lines = Vec::new();
                let Some(err_stream) = stderr else {
                    return lines;
                };
                let mut last_pct: u8 = 10;
                let reader = BufReader::new(err_stream);
                for line in std::io::BufRead::lines(reader).map_while(Result::ok) {
                    if let Some((done, total)) = parse_progress_line(&line)
                        && total > 0
                    {
                        let scaled = 10 + ((done.min(total) * 89) / total);
                        let pct = (scaled as u8).clamp(10, 99);
                        if pct > last_pct {
                            last_pct = pct;
                            eprintln!(
                                "job {job_id}  stage=rendering  progress={pct}%  ({done}/{total} frames)"
                            );
                            registry.update_progress(
                                &job_id,
                                JobStatusVO::Running,
                                JobProgressVO::new(
                                    job_id,
                                    "rendering",
                                    pct,
                                    format!(
                                        "rendering {} ({done}/{total} frames)",
                                        render_format.label()
                                    ),
                                ),
                                None,
                                None,
                            );
                            if persist {
                                persistence::save_job_record(registry.get(&job_id));
                            }
                        }
                    } else if !line.trim().is_empty() {
                        lines.push(line);
                    }
                }
                lines
            });

            let wait_result = loop {
                if interrupted.load(Ordering::SeqCst) {
                    terminate_and_reap_child(&mut child);
                    if out_arg.is_file() {
                        let _ = std::fs::remove_file(out_arg);
                    }
                    break Err(JobError::new("render interrupted by signal".to_owned()));
                }
                match child.try_wait() {
                    Ok(Some(status)) => break Ok(status),
                    Ok(None) => std::thread::sleep(Duration::from_millis(25)),
                    Err(err) => {
                        terminate_and_reap_child(&mut child);
                        break Err(JobError::new(format!(
                            "failed while waiting for {executable}: {err}"
                        )));
                    }
                }
            };

            let collected_stderr = stderr_handle.join().unwrap_or_default();
            match wait_result {
                Ok(status) => Ok((status, collected_stderr)),
                Err(err) => Err(err),
            }
        })?;

        if !status.success() {
            let detail = stderr_lines.join("\n");
            let detail = detail.trim();
            let msg = if detail.is_empty() {
                format!("{executable} render exited with status {status}")
            } else {
                format!("{executable} render failed ({status}): {detail}")
            };
            return Err(JobError::new(msg));
        }

        Ok(())
    }
}

/// Terminate `child` cleanly (`SIGTERM` with a brief grace period on Unix,
/// falling back to `SIGKILL`) and reap it so no orphan/zombie remains.
fn terminate_and_reap_child(child: &mut std::process::Child) {
    #[cfg(unix)]
    {
        let pid = child.id().to_string();
        let _ = Command::new("kill")
            .args(["-TERM", &pid])
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .status();
        for _ in 0..20 {
            if matches!(child.try_wait(), Ok(Some(_))) {
                return;
            }
            std::thread::sleep(Duration::from_millis(25));
        }
    }
    let _ = child.kill();
    let _ = child.wait();
}

/// Parameters for a single `effectcraft-cli` render invocation; bundles the
/// path, format and job context passed to `invoke_effectcraft_render`.
struct RenderInvocation<'a> {
    registry: &'a dyn IJobRegistryProtocol,
    job_id: JobId,
    ecproj_path: &'a Path,
    out_arg: &'a Path,
    render_format: &'a RenderFormatVO,
    frame: Option<u32>,
    executable: &'a str,
}

/// RAII guard that unregisters `SIGINT`/`SIGTERM` flag handlers on drop.
struct SignalGuard {
    ids: Vec<SigId>,
}

impl SignalGuard {
    fn register(flag: Arc<AtomicBool>) -> Self {
        let mut ids = Vec::new();
        if let Ok(id) = signal_hook::flag::register(signal_hook::consts::SIGINT, Arc::clone(&flag))
        {
            ids.push(id);
        }
        #[cfg(unix)]
        if let Ok(id) = signal_hook::flag::register(signal_hook::consts::SIGTERM, flag) {
            ids.push(id);
        }
        Self { ids }
    }
}

impl Drop for SignalGuard {
    fn drop(&mut self) {
        for id in self.ids.drain(..) {
            signal_hook::low_level::unregister(id);
        }
    }
}

/// Parse an `effectcraft-cli render --progress` stderr line:
/// `progress <frames_done> <total_frames> <elapsed_s> <eta_s|->`.
#[must_use]
pub fn parse_progress_line(line: &str) -> Option<(u64, u64)> {
    let mut parts = line.split_whitespace();
    if parts.next()? != "progress" {
        return None;
    }
    let done: u64 = parts.next()?.parse().ok()?;
    let total: u64 = parts.next()?.parse().ok()?;
    Some((done, total))
}

/// File stem of the input path (falls back to `"untitled"`).
fn input_stem(input_path: &Path) -> &str {
    input_path
        .file_stem()
        .and_then(|s| s.to_str())
        .unwrap_or("untitled")
}
