//! Job render capability: render a queued job via `effectcraft-cli`.
//!
//! Implements `IJobRenderProtocol` for the Job feature. Two render formats
//! are supported: `mp4` (single H.264 file) and `png-sequence` (PNG frame
//! sequence under `<work_dir>/<job_id>/frames/`).
//!
//! Encoding contract (PRD, BE-S3-015): MP4 renders pass the canonical
//! `PsdToMp4Config` CRF to `effectcraft-cli` via `--rate-control quality
//! --video-quality <crf>`; the codec is selected by `--format h264`. The
//! encoder speed preset is not exposed by `effectcraft-cli` 0.27.0, so the
//! engine default applies (documented in `PsdToMp4Config`).

use std::io::BufReader;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::Arc;
use std::sync::atomic::{AtomicBool, Ordering};
use std::time::{Duration, Instant};

use psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config;
use signal_hook::SigId;

use crate::contract_job_protocol::IJobRegistryProtocol;
use crate::contract_job_protocol::IJobRenderProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_vo::{
    JobConfigVO, JobErrorDetailVO, JobId, JobProgressVO, JobRunVO, JobStatusVO, OutputPathVO,
    RenderFormatVO,
};
use crate::utility_job_paths::{job_ecproj_path, job_frames_dir};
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

        if !matches!(
            run.status,
            JobStatusVO::Queued | JobStatusVO::Failed | JobStatusVO::Cancelled
        ) {
            return Err(JobError::invalid_operation(format!(
                "job '{job_id}' is in '{}' state; render_job requires a queued, failed, or cancelled job",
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
        // Per-job scene identity so jobs sharing a work dir never render each
        // other's .ecproj (BE-S3-003).
        let ecproj_path = job_ecproj_path(work_dir, &job_id);

        if !ecproj_path.is_file() {
            return Err(JobError::invalid_operation(format!(
                "input .ecproj not found: {} (retry requires the existing project; restore it or create a new job)",
                ecproj_path.display(),
            )));
        }

        // Hold a process-wide advisory lock until the encoder is reaped. A
        // cancelled record can become visible before its encoder exits.
        let lock_path = if self.persist {
            let path = persistence::job_registry_path().with_file_name("active-render.lock");
            if let Some(dir) = path.parent() {
                std::fs::create_dir_all(dir).map_err(|err| {
                    JobError::domain(format!("cannot create render lock directory: {err}"))
                })?;
            }
            path
        } else {
            std::env::temp_dir().join(format!(
                "psd-timelapse-render-{}-{:p}.lock",
                std::process::id(),
                registry as *const dyn IJobRegistryProtocol as *const ()
            ))
        };
        let render_lock = std::fs::OpenOptions::new()
            .create(true)
            .truncate(false)
            .read(true)
            .write(true)
            .open(&lock_path)
            .map_err(|err| JobError::domain(format!("cannot open render lock: {err}")))?;
        render_lock.try_lock().map_err(|err| {
            JobError::queue_busy(format!(
                "an active render is still running; cannot render job '{job_id}': {err}"
            ))
        })?;

        // Resolve the effective `--out` argument and the path to report back.
        let stem = input_stem(Path::new(&run.input_path.0));
        let (out_arg, frames_dir): (PathBuf, Option<PathBuf>) =
            if render_format == RenderFormatVO::PngSequence {
                let frames_dir = job_frames_dir(work_dir, &job_id);
                (frames_dir.join(format!("{stem}.png")), Some(frames_dir))
            } else {
                // MP4 output is the per-job path recorded at queue time.
                (output_path.to_path_buf(), None)
            };

        let rendering_progress = JobProgressVO::new(
            job_id,
            "rendering",
            10,
            format!("rendering {} via effectcraft-cli", render_format.label()),
        );
        // Claim the job: cross-process atomic claim on the persisted ledger when
        // persistence is on (FR-JOB-005), otherwise the in-memory registry CAS.
        let control = if self.persist {
            Some(persistence::lock_job_control()?)
        } else {
            None
        };
        if self.persist {
            registry.refresh()?;
        }
        let _claimed = if self.persist {
            let claimed = persistence::claim_job_for_render(
                &job_id,
                rendering_progress,
                std::process::id(),
                &persistence::job_registry_path(),
            )?;
            registry.replace_record(claimed.clone());
            claimed
        } else {
            registry.try_transition_from_queued(&job_id, rendering_progress)?
        };
        drop(control);
        let started = Instant::now();

        // PNG sequences must be written under a dedicated frames directory;
        // create it before invoking the encoder (post-claim, so a failure
        // is recorded as `Failed`, not silently retried).
        if let Some(frames_dir) = &frames_dir
            && let Err(err) = (|| {
                if matches!(run.status, JobStatusVO::Failed | JobStatusVO::Cancelled)
                    && frames_dir.exists()
                {
                    std::fs::remove_dir_all(frames_dir)?;
                }
                std::fs::create_dir_all(frames_dir)
            })()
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
            frames_dir: frames_dir.as_deref(),
            render_format: &render_format,
            frame,
            executable,
        }) {
            Ok(()) => {
                let _control = if self.persist {
                    Some(persistence::lock_job_control()?)
                } else {
                    None
                };
                if self.persist {
                    registry.refresh()?;
                }
                let completion_output = frames_dir
                    .as_ref()
                    .map(|dir| OutputPathVO(dir.to_string_lossy().into_owned()));
                let duration_s = started.elapsed().as_secs_f64();
                let finished = registry.try_finish(
                    &job_id,
                    JobStatusVO::Completed,
                    JobProgressVO::new(job_id, "rendered", 100, "render complete"),
                    None,
                    completion_output,
                    Some(duration_s),
                );
                if !finished {
                    // Cancelled (or otherwise terminal) mid-render: never
                    // resurrect it as Completed (BE-S3-001).
                    return Err(JobError::domain(format!(
                        "job '{job_id}' was cancelled before render completion"
                    )));
                }
                if self.persist {
                    persistence::save_job_record(registry.get(&job_id))?;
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
    /// at ~65% is not reported back as 0% by `job status` (issue #677). A
    /// terminal record (e.g. cancelled mid-render) is never overwritten.
    fn mark_failed(&self, registry: &dyn IJobRegistryProtocol, job_id: JobId, err: &JobError) {
        let _control = if self.persist {
            match persistence::lock_job_control() {
                Ok(lock) => Some(lock),
                Err(err) => {
                    tracing::error!("cannot lock job control: {err}");
                    return;
                }
            }
        } else {
            None
        };
        let local_percent = registry
            .get(&job_id)
            .and_then(|run| run.progress)
            .map(|p| p.percent)
            .unwrap_or(0);
        if self.persist
            && let Err(err) = registry.refresh()
        {
            tracing::error!("cannot refresh job state: {err}");
            return;
        }
        let err_msg = err.to_string();
        let last_percent = registry
            .get(&job_id)
            .and_then(|run| run.progress)
            .map(|progress| progress.percent)
            .unwrap_or(0)
            .max(local_percent);
        let finished = registry.try_finish(
            &job_id,
            JobStatusVO::Failed,
            JobProgressVO::new(job_id, "failed", last_percent, &err_msg),
            Some(JobErrorDetailVO::new(err_msg)),
            None,
            None,
        );
        if finished && self.persist {
            log_persist_error(persistence::save_job_record(registry.get(&job_id)));
        }
    }

    fn invoke_effectcraft_render(&self, invocation: &RenderInvocation) -> Result<(), JobError> {
        let registry = invocation.registry;
        let job_id = invocation.job_id;
        let ecproj_path = invocation.ecproj_path;
        let out_arg = invocation.out_arg;
        let frames_dir = invocation.frames_dir;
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
        cmd.arg("--progress").arg("--gpu");
        // PRD encode contract: carry the canonical CRF to the encoder for MP4.
        // effectcraft-cli 0.27.0 maps `--rate-control quality --video-quality N`
        // to the H.264 constant-rate-factor; the codec is `--format h264`.
        if *render_format == RenderFormatVO::Mp4 {
            let config = PsdToMp4Config::default();
            cmd.arg("--rate-control")
                .arg("quality")
                .arg("--video-quality")
                .arg(config.crf.to_string());
        }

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
                            let _control = if persist {
                                match persistence::lock_job_control() {
                                    Ok(lock) => Some(lock),
                                    Err(err) => { tracing::error!("cannot lock job control: {err}"); continue; }
                                }
                            } else { None };
                            if persist && let Err(err) = registry.refresh() {
                                tracing::error!("cannot refresh job state: {err}");
                                continue;
                            }
                            // Skip telemetry once the record is terminal (e.g.
                            // cancelled): never resurrect it (BE-S3-001).
                            let terminal = registry
                                .get(&job_id)
                                .is_some_and(|run| run.status.is_terminal());
                            if terminal {
                                continue;
                            }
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
                            // Throttle ledger writes to every 10% instead of
                            // every percent tick (BE-S4-001).
                            if persist && pct.is_multiple_of(10) {
                                log_persist_error(persistence::save_job_record(
                                    registry.get(&job_id),
                                ));
                            }
                        }
                    } else if !line.trim().is_empty() {
                        lines.push(line);
                    }
                }
                lines
            });

            let mut last_disk_check = Instant::now();
            let wait_result = loop {
                // Cancel detection: in-memory registry (same-process TUI) plus
                // a throttled poll of the persisted record (second CLI process).
                let cancelled = registry
                    .get(&job_id)
                    .is_some_and(|run| run.status == JobStatusVO::Cancelled)
                    || (persist && last_disk_check.elapsed() >= Duration::from_millis(500) && {
                        last_disk_check = Instant::now();
                        persistence::load_jobs_from_path(&persistence::job_registry_path())
                            .iter()
                            .any(|r| r.job_id == job_id && r.status == JobStatusVO::Cancelled)
                    });
                if interrupted.load(Ordering::SeqCst) || cancelled {
                    if cancelled {
                        // Mirror the persisted terminal record into the
                        // in-memory registry so the failure/completion writes
                        // below cannot overwrite Cancelled (BE-S3-001,
                        // cross-process cancel).
                        if let Some(record) =
                            persistence::load_jobs_from_path(&persistence::job_registry_path())
                                .into_iter()
                                .find(|r| r.job_id == job_id && r.status.is_terminal())
                        {
                            registry.replace_record(record);
                        }
                    }
                    terminate_and_reap_child(&mut child);
                    remove_partial_output(out_arg, frames_dir);
                    break Err(if cancelled {
                        JobError::domain(format!("job '{job_id}' cancelled during render"))
                    } else {
                        JobError::new("render interrupted by signal".to_owned())
                    });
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

/// Log a persistence failure without aborting an in-flight encode; the
/// orchestrator's own save propagates the error to the caller (BE-S2-001).
fn log_persist_error(result: Result<(), JobError>) {
    if let Err(err) = result {
        tracing::error!("job render persistence failed: {err}");
        eprintln!("job persistence warning: {err}");
    }
}

/// Remove partial output (MP4 file or PNG frames dir) after cancel/interrupt.
fn remove_partial_output(out_arg: &Path, frames_dir: Option<&Path>) {
    if out_arg.is_file() {
        let _ = std::fs::remove_file(out_arg);
    }
    if let Some(dir) = frames_dir
        && dir.is_dir()
    {
        let _ = std::fs::remove_dir_all(dir);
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
    frames_dir: Option<&'a Path>,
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
