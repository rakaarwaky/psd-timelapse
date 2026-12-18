//! Thin CLI surface over the local System controller aggregate.

use std::io::{self, Write};
use std::sync::{Arc, Mutex};

use psd_shared::taxonomy_common_vo::{FilePath, Uuid};
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::taxonomy_system_request_vo::SystemRequestVO;
use psd_system::taxonomy_system_vo::{
    ProgressSnapshotVO, RenderRequestVO, RunResultVO, SystemProgressCallback,
};
use serde_json::json;

use crate::taxonomy_cli_error::CliError;
use crate::taxonomy_cli_vo::CliRenderOptions;

/// Print a JSON value, converting serialisation failures into `CliError`
/// instead of silently swallowing them (exit 0 with empty stdout).
fn print_json<T: serde::Serialize>(value: &T) -> Result<(), CliError> {
    let formatted = serde_json::to_string_pretty(value)
        .map_err(|e| CliError::ExecutionFailed(format!("failed to serialise result: {e}")))?;
    println!("{formatted}");
    Ok(())
}

/// Delegate CLI lifecycle actions to the injected System aggregate seam.
pub struct SystemCommand {
    orchestrator: Arc<dyn ISystemAggregate>,
}

impl SystemCommand {
    /// Construct a `SystemCommand` backed by `orchestrator`.
    #[must_use]
    pub fn new(orchestrator: Arc<dyn ISystemAggregate>) -> Self {
        Self { orchestrator }
    }

    /// Start one render, print the run ID, and optionally wait for progress.
    ///
    /// Exit-code semantics: with `--wait`, blocks until completion, streams
    /// progress, prints the terminal `RunResultVO` JSON, and exits `0` when
    /// completed or `1` otherwise. Without `--wait`, starts the job on the
    /// orchestrator's in-process worker thread and returns `0` immediately;
    /// because Rust does not join detached threads when `main` exits, a
    /// non-`--wait` CLI process terminates any still-running in-process worker
    /// upon exit (pass `--wait` for completion and progress; DS-CLI-007).
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if request validation or aggregate execution fails.
    pub fn run_start(
        &self,
        input_path: &str,
        output_path: Option<&str>,
        wait: bool,
        options: &CliRenderOptions,
        progress_callback: Option<SystemProgressCallback>,
    ) -> Result<i32, CliError> {
        let mut request = RenderRequestVO::new(PsdFilePathVO::new(input_path))?;
        if let Some(out) = output_path {
            request = request.with_output_path(FilePath::new(out));
        }
        request = request.with_png_sequence(options.png_sequence);
        if let Some(backend) = &options.raster_backend {
            request = request.with_raster_backend(backend.clone());
        }
        if let Some(bg) = &options.background {
            request = request.with_background(bg.clone())?;
        }
        if options.no_render {
            request = request.with_no_render();
        }
        request.validate()?;

        let caller_owns_progress = progress_callback.is_some();
        let cb: SystemProgressCallback = if let Some(cb) = progress_callback {
            cb
        } else {
            let last_line_len = Arc::new(Mutex::new(0usize));
            Arc::new(move |snapshot: ProgressSnapshotVO| {
                let line = format!(
                    "\r  [{:>11}] {:5.1}%  {}",
                    snapshot.progress.stage.as_str(),
                    snapshot.percent(),
                    snapshot.message.value
                );
                let mut guard = crate::root_cli_container::lock_unpoisoned(&last_line_len);
                let pad = guard.saturating_sub(line.len());
                print!("{line}{}", " ".repeat(pad));
                let _ = io::stdout().flush();
                *guard = line.len();
            })
        };

        let response = self
            .orchestrator
            .execute(SystemRequestVO::start_render(request, Some(cb)))?;
        let handle = response
            .handle
            .ok_or_else(|| CliError::ExecutionFailed("no active render to start".to_owned()))?;

        // Progress callbacks may have left a `\r` line on screen without a
        // newline; terminate it before printing the identifier lines.
        if !caller_owns_progress {
            println!();
        }
        println!("Job ID: {}", handle.run_id);
        if let Some(out) = &handle.output_path {
            println!("Output: {}", out.value);
        }
        if handle.queued {
            println!("Queued: waiting for active job to finish.");
        }

        if !wait {
            println!(
                "Started in-process; use --wait to stream progress until the render finishes."
            );
        }

        if wait {
            let wait_resp = self
                .orchestrator
                .execute(SystemRequestVO::wait_for_completion(handle.run_id))?;
            let result = wait_resp.result.ok_or_else(|| {
                CliError::ExecutionFailed("wait_for_completion returned no result".to_owned())
            })?;
            // On `--wait` (which owns stdout), the terminal JSON result is
            // printed after the job identifiers (prose first, then JSON).
            Self::print_result(&result)?;
            return Ok(i32::from(!result.completed()));
        }
        Ok(0)
    }

    /// Start one render, wait for completion, and print terminal evidence.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if request validation or aggregate execution fails.
    pub fn run_render(
        &self,
        input_path: &str,
        output_path: Option<&str>,
        options: &CliRenderOptions,
        progress_callback: Option<SystemProgressCallback>,
    ) -> Result<i32, CliError> {
        self.run_start(input_path, output_path, true, options, progress_callback)
    }

    /// List all active, queued, and terminal jobs, oldest first.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if querying the System aggregate fails.
    pub fn run_job_list(&self) -> Result<i32, CliError> {
        let response = self.orchestrator.execute(SystemRequestVO::list_runs())?;
        let items = response.runs_list.unwrap_or_default();
        let rows: Vec<_> = items
            .into_iter()
            .map(|item| {
                json!({
                    "id": item.run_id.to_string(),
                    "state": item.state.as_str(),
                    "input": item.input_path,
                    "started_at": item.started_at.map(|ts| ts.to_iso8601()).unwrap_or_default(),
                })
            })
            .collect();
        print_json(&rows)?;
        Ok(0)
    }

    /// Print the current controller state and progress for one run.
    ///
    /// Terminal (completed/cancelled/failed/queued) runs tolerantly report
    /// `percent: 0.0` with their state rather than erroring: `job status`
    /// must work for any run id (DS-CLI-007).
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if `run_id` is invalid or no state exists.
    pub fn run_status(&self, run_id: Option<&str>) -> Result<i32, CliError> {
        let parsed_id = Self::parse_run_id(run_id)?;
        let state_response = self
            .orchestrator
            .execute(SystemRequestVO::get_state(parsed_id))?;
        let state = state_response
            .state
            .ok_or_else(|| CliError::ExecutionFailed("get_state returned no state".to_owned()))?;
        let progress_response = self
            .orchestrator
            .execute(SystemRequestVO::get_progress(parsed_id))?;
        let payload = Self::status_payload(parsed_id, &state, progress_response.progress);
        print_json(&payload)?;
        Ok(0)
    }

    /// Build the `job status` JSON payload from the run state and progress snapshot.
    ///
    /// Extracted from [`Self::run_status`] so the printed fields can be tested
    /// without capturing stdout: terminal runs without a progress snapshot
    /// report `percent: 0.0` and the run's own stage, never a hardcoded value.
    pub(crate) fn status_payload(
        parsed_id: Option<Uuid>,
        state: &psd_shared::taxonomy_pipeline_state_vo::PipelineStage,
        progress_opt: Option<ProgressSnapshotVO>,
    ) -> serde_json::Value {
        let progress_id = progress_opt.as_ref().map(|p| p.run_id.to_string());
        let (percent, stage, message) = match progress_opt {
            Some(p) => (
                p.percent(),
                p.progress.stage.as_str().to_owned(),
                p.message.value.clone(),
            ),
            None => (0.0, state.as_str().to_owned(), String::new()),
        };

        json!({
            "run_id": parsed_id
                .map(|id| id.to_string())
                .or(progress_id)
                .unwrap_or_else(|| "<unknown>".to_owned()),
            "state": state.as_str(),
            "percent": percent,
            "stage": stage,
            "message": message,
        })
    }

    /// Request cancellation of the active or queued run.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if `run_id` is invalid or no active render exists.
    pub fn run_cancel(&self, run_id: Option<&str>) -> Result<i32, CliError> {
        let parsed_id = Self::parse_run_id(run_id)?;
        let response = self
            .orchestrator
            .execute(SystemRequestVO::cancel_render(parsed_id))?;
        if !response.cancelled {
            return Err(CliError::ExecutionFailed(
                "no active render to cancel".to_owned(),
            ));
        }
        let payload = json!({ "cancelled": true });
        print_json(&payload)?;
        Ok(0)
    }

    /// Initialize local `.psdtimelapse` workspace with XDG symlinks.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if workspace initialization fails.
    pub fn run_init(&self, target_dir: Option<&str>) -> Result<i32, CliError> {
        let response = self.orchestrator.execute(SystemRequestVO::init_workspace(
            target_dir.map(FilePath::new),
        ))?;
        let result = response.workspace_init.unwrap_or_default();
        print_json(&result)?;
        Ok(0)
    }

    fn parse_run_id(run_id: Option<&str>) -> Result<Option<Uuid>, CliError> {
        match run_id {
            None => Ok(None),
            Some(raw) => {
                let parsed = uuid::Uuid::parse_str(raw)
                    .map_err(|err| CliError::Usage(format!("Invalid run ID '{raw}': {err}")))?;
                Ok(Some(Uuid::from_uuid(parsed)))
            }
        }
    }

    fn print_result(result: &RunResultVO) -> Result<(), CliError> {
        let payload = json!({
            "run_id": result.run_id.to_string(),
            "state": result.state.as_str(),
            "input_path": result.input_path.value,
            "video_path": result.video_path.as_ref().map(|p| &p.value),
            "scripting_manifest_path": result.scripting_manifest_path.as_ref().map(|p| &p.value),
            "animator_manifest_path": result.animator_manifest_path.as_ref().map(|p| &p.value),
            "total_frames": result.total_frames.value,
            "fps": result.frame_rate.fps,
            "error": result.error.as_ref().map(|err| json!({
                "code": err.code.as_str(),
                "message": err.message.value,
                "stage": err.stage.as_str(),
            })),
        });
        print_json(&payload)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
    use psd_system::taxonomy_system_vo::MessageVO;

    #[test]
    fn status_payload_reports_terminal_run_without_progress() {
        // A terminal run has no progress snapshot: percent must be 0.0 and
        // stage must be the run's own state, not a hardcoded value.
        let payload = SystemCommand::status_payload(None, &PipelineStage::Completed, None);
        assert_eq!(payload["state"], "completed");
        assert_eq!(payload["percent"], 0.0);
        assert_eq!(payload["stage"], "completed");
        assert_eq!(payload["message"], "");
    }

    #[test]
    fn status_payload_reports_progress_when_present() {
        let snap = ProgressSnapshotVO {
            run_id: Uuid::new(),
            progress: psd_shared::taxonomy_pipeline_state_vo::PipelineProgress::new(
                PipelineStage::Compositing,
                12,
                30,
                "frame 12/30",
            ),
            message: MessageVO::new("frame 12/30"),
            overall_percent: 42.5,
        };
        let payload = SystemCommand::status_payload(None, &PipelineStage::Compositing, Some(snap));
        assert_eq!(payload["state"], "compositing");
        assert_eq!(payload["percent"], 42.5);
        assert_eq!(payload["stage"], "compositing");
        assert_eq!(payload["message"], "frame 12/30");
    }

    #[test]
    fn status_payload_pending_state_without_progress() {
        let payload = SystemCommand::status_payload(None, &PipelineStage::Queued, None);
        assert_eq!(payload["state"], "queued");
        assert_eq!(payload["percent"], 0.0);
        assert_eq!(payload["stage"], "queued");
    }
}
