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

    /// Return a reference to the underlying `ISystemAggregate`.
    #[must_use]
    pub fn aggregate(&self) -> &Arc<dyn ISystemAggregate> {
        &self.orchestrator
    }

    /// Start one render, print the run ID, and optionally wait for progress.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if request validation or aggregate execution fails.
    pub fn run_start(
        &self,
        input_path: &str,
        output_path: Option<&str>,
        wait: bool,
        options: &CliRenderOptions<'_>,
        progress_callback: Option<SystemProgressCallback>,
    ) -> Result<i32, CliError> {
        let mut request = RenderRequestVO::new(PsdFilePathVO::new(input_path))?;
        if let Some(out) = output_path {
            request = request.with_output_path(FilePath::new(out));
        }
        request = request.with_png_sequence(options.png_sequence);
        if let Some(backend) = options.raster_backend {
            request = request.with_raster_backend(backend);
        }
        if let Some(bg) = options.background {
            request = request.with_background(bg)?;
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
                let mut guard = last_line_len.lock().unwrap_or_else(|e| e.into_inner());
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

        println!("Job ID: {}", handle.run_id);
        if let Some(out) = &handle.output_path {
            println!("Output: {}", out.value);
        }
        if handle.queued {
            println!("Queued: waiting for active job to finish.");
        }

        if wait {
            if !caller_owns_progress {
                println!();
            }
            let wait_resp = self
                .orchestrator
                .execute(SystemRequestVO::wait_for_completion(handle.run_id))?;
            let result = wait_resp.result.ok_or_else(|| {
                CliError::ExecutionFailed("wait_for_completion returned no result".to_owned())
            })?;
            Self::print_result(&result);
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
        options: &CliRenderOptions<'_>,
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
        if let Ok(formatted) = serde_json::to_string_pretty(&rows) {
            println!("{formatted}");
        }
        Ok(0)
    }

    /// Print the current controller state and progress for one run.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if `run_id` is invalid or no active render exists.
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
        let progress = progress_response
            .progress
            .ok_or_else(|| CliError::ExecutionFailed("no active render to show".to_owned()))?;

        let payload = json!({
            "run_id": progress.run_id.to_string(),
            "state": state.as_str(),
            "percent": progress.percent(),
            "stage": progress.progress.stage.as_str(),
            "message": progress.message.value,
        });
        if let Ok(formatted) = serde_json::to_string_pretty(&payload) {
            println!("{formatted}");
        }
        Ok(0)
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
        if let Ok(formatted) = serde_json::to_string(&json!({ "cancelled": true })) {
            println!("{formatted}");
        }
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
        if let Ok(formatted) = serde_json::to_string_pretty(&result) {
            println!("{formatted}");
        }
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

    fn print_result(result: &RunResultVO) {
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
        if let Ok(formatted) = serde_json::to_string_pretty(&payload) {
            println!("{formatted}");
        }
    }
}
