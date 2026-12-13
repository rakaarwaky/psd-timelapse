//! Agent orchestration for one local sequential PSD-to-MP4 run.
//!
//! `SystemOrchestrator` injects **6** `ISystem*Protocol` subsystems
//! (configuration, workspace, progress, evidence, pipeline, and logging)
//! per AES405-11 and §7.7. All agent logging is routed through
//! `ISystemLoggingProtocol` with zero direct global logger calls.

use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, Ordering};
use std::sync::{Arc, Condvar, Mutex};
use std::thread;
use std::time::{Duration as StdDuration, Instant};

use psd_shared::taxonomy_common_error::{CommonDomainError, PipelineTimeoutError};
use psd_shared::taxonomy_common_vo::{Duration, FilePath, Uuid};
use psd_shared::taxonomy_pipeline_state_error::PipelineStateError;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};
use psd_shared::utility_common_request_context::{current_request_id, with_request_id};

use crate::contract_system_aggregate::ISystemAggregate;
use crate::contract_system_protocol::{
    ISystemConfigurationProtocol, ISystemEvidenceProtocol, ISystemLoggingProtocol,
    ISystemPipelineProtocol, ISystemProgressProtocol, ISystemWorkspaceProtocol,
    PipelineProgressCallback,
};
use crate::taxonomy_system_error::{SystemControllerError, SystemDomainError, SystemErrorCode};
use crate::taxonomy_system_request_vo::{SystemOperationVO, SystemRequestVO, SystemResponseVO};
use crate::taxonomy_system_vo::{
    ListRunsItemVO, MessageVO, ProgressSnapshotVO, QueuedJobVO, RenderRequestVO, RunErrorVO,
    RunHandleVO, RunPathsVO, RunResultVO, RunState, RunThreadSpec, SystemConfigVO,
    SystemProgressCallback, SystemStageTimeouts, Timestamp, WorkspaceInitResult,
};
use crate::utility_orphan_cleanup::scan_terminal_runs;
use crate::utility_system_helpers::lock_unpoisoned;

// ─── Block 1: Module Declaration ────────────────────────────────────────────────────

struct OrchestratorCore {
    configuration: Arc<dyn ISystemConfigurationProtocol>,
    workspace: Arc<dyn ISystemWorkspaceProtocol>,
    progress_service: Arc<dyn ISystemProgressProtocol>,
    evidence: Arc<dyn ISystemEvidenceProtocol>,
    pipeline: Arc<dyn ISystemPipelineProtocol>,
    logging: Arc<dyn ISystemLoggingProtocol>,
    stage_timeouts: SystemStageTimeouts,
    run_state: Mutex<RunState>,
    done_condvar: Condvar,
    cancel_tokens: Mutex<HashMap<Uuid, Arc<AtomicBool>>>,
    cancel_sync: Mutex<()>,
}

/// Coordinate injected System services and downstream pipeline contracts.
pub struct SystemOrchestrator {
    core: Arc<OrchestratorCore>,
}

struct RunAttemptContext<'a> {
    run_id: Uuid,
    request: &'a RenderRequestVO,
    paths: &'a RunPathsVO,
    config: &'a SystemConfigVO,
    started_at: Timestamp,
    progress_callback: Option<&'a SystemProgressCallback>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────────────

impl ISystemAggregate for SystemOrchestrator {
    fn execute(&self, request: SystemRequestVO) -> Result<SystemResponseVO, SystemDomainError> {
        let op = request.operation;
        let mut resp = SystemResponseVO::new(op);
        match op {
            SystemOperationVO::LoadConfig => {
                resp.config = Some(self.load_config()?);
            }
            SystemOperationVO::StartRender => {
                let Some(render_req) = request.request else {
                    let state = self.get_state(None);
                    return Err(SystemControllerError::new(
                        SystemErrorCode::ValidationFailed,
                        MessageVO::new("START_RENDER requires a request"),
                        state,
                    )
                    .into());
                };
                resp.handle = Some(self.start_render(render_req, request.progress_callback)?);
            }
            SystemOperationVO::RetryRender => {
                resp.handle = Some(self.retry_render(request.run_id, request.progress_callback)?);
            }
            SystemOperationVO::GetState => {
                resp.state = Some(self.get_state(request.run_id));
            }
            SystemOperationVO::GetProgress => {
                resp.progress = Some(self.get_progress(request.run_id)?);
            }
            SystemOperationVO::CancelRender => {
                resp.cancelled = self.cancel_render(request.run_id);
                resp.state = Some(self.get_state(None));
            }
            SystemOperationVO::GetRunResult => {
                resp.result = self.get_run_result(request.run_id);
            }
            SystemOperationVO::WaitForCompletion => {
                let Some(run_id) = request.run_id else {
                    let state = self.get_state(None);
                    return Err(SystemControllerError::new(
                        SystemErrorCode::ValidationFailed,
                        MessageVO::new("WAIT_FOR_COMPLETION requires a run_id"),
                        state,
                    )
                    .into());
                };
                resp.result = Some(self.wait_for_completion(run_id, request.timeout)?);
            }
            SystemOperationVO::InitWorkspace => {
                resp.workspace_init = Some(self.init_workspace(request.target_dir.as_ref())?);
            }
            SystemOperationVO::ListRuns => {
                resp.runs_list = Some(self.list_runs());
            }
            SystemOperationVO::GetQueuedCount => {
                resp.runs_list = Some(self.queue_snapshot());
            }
        }
        Ok(resp)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────────────

impl Clone for SystemOrchestrator {
    fn clone(&self) -> Self {
        Self {
            core: Arc::clone(&self.core),
        }
    }
}

impl std::fmt::Debug for SystemOrchestrator {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("SystemOrchestrator")
            .field("stage_timeouts", &self.core.stage_timeouts)
            .finish()
    }
}

impl SystemOrchestrator {
    /// Construct a `SystemOrchestrator` with all 6 injected protocol subsystems.
    #[must_use]
    pub fn new(
        configuration: Arc<dyn ISystemConfigurationProtocol>,
        workspace: Arc<dyn ISystemWorkspaceProtocol>,
        progress: Arc<dyn ISystemProgressProtocol>,
        evidence: Arc<dyn ISystemEvidenceProtocol>,
        pipeline: Arc<dyn ISystemPipelineProtocol>,
        logging: Arc<dyn ISystemLoggingProtocol>,
        stage_timeouts: Option<SystemStageTimeouts>,
    ) -> Self {
        Self {
            core: Arc::new(OrchestratorCore {
                configuration,
                workspace,
                progress_service: progress,
                evidence,
                pipeline,
                logging,
                stage_timeouts: stage_timeouts.unwrap_or_default(),
                run_state: Mutex::new(RunState::default()),
                done_condvar: Condvar::new(),
                cancel_tokens: Mutex::new(HashMap::new()),
                cancel_sync: Mutex::new(()),
            }),
        }
    }

    /// Return validated local configuration from the injected capability.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError` when configuration loading or validation fails.
    pub fn load_config(&self) -> Result<SystemConfigVO, SystemDomainError> {
        self.core.configuration.load()
    }

    /// Accept one request and execute it asynchronously through the pipeline.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError` when configuration, input validation, workspace preparation,
    /// or thread spawning fails.
    pub fn start_render(
        &self,
        request: RenderRequestVO,
        progress_callback: Option<SystemProgressCallback>,
    ) -> Result<RunHandleVO, SystemDomainError> {
        request.validate()?;
        let mut rs = lock_unpoisoned(&self.core.run_state);
        let run_id = Uuid::new();
        let request_id = current_request_id();

        let config = self.core.configuration.load().map_err(|err| {
            SystemControllerError::new(
                SystemErrorCode::ConfigInvalid,
                MessageVO::new(err.to_string()),
                PipelineStage::Validating,
            )
        })?;
        self.validate_input(&request)?;

        if let Some(active_id) = rs.active_run_id {
            rs.queue.push_back(QueuedJobVO {
                run_id,
                request: request.clone(),
                progress_callback,
                queued_at: Timestamp::now(),
            });
            self.core
                .logging
                .info(&format!("render {run_id} queued behind active {active_id}"));
            return Ok(RunHandleVO {
                run_id,
                state: PipelineStage::Queued,
                input_path: request.input_path,
                queued: true,
                output_path: None,
            });
        }

        let paths = self
            .core
            .workspace
            .prepare(run_id, &request, &config)
            .map_err(|err| {
                SystemControllerError::new(
                    SystemErrorCode::OutputUnavailable,
                    MessageVO::new(err.to_string()),
                    PipelineStage::Validating,
                )
            })?;
        self.core.evidence.initialize(&paths).map_err(|err| {
            SystemControllerError::new(
                SystemErrorCode::OutputUnavailable,
                MessageVO::new(err.to_string()),
                PipelineStage::Validating,
            )
        })?;

        let prev_last_run_id = rs.last_run_id;
        let prev_last_request = rs.last_request.clone();
        let prev_last_paths = rs.last_paths.clone();
        let prev_last_result = rs.last_result.clone();
        let prev_state = rs.state;
        let prev_last_snapshot = rs.last_snapshot.clone();

        let (snapshot, cancel_token) =
            Self::activate_run_state(&self.core, &mut rs, run_id, &request, &paths);
        drop(rs);
        self.core.evidence.record_progress(&snapshot);
        if let Some(cb) = progress_callback.as_ref() {
            cb(snapshot);
        }

        let spawned = Self::spawn_run_thread(
            Arc::clone(&self.core),
            RunThreadSpec {
                run_id,
                request: request.clone(),
                paths: paths.clone(),
                config,
                progress_callback: progress_callback.clone(),
                cancel_token,
                request_id,
            },
        );

        match spawned {
            Ok(handle) => {
                let mut rs = lock_unpoisoned(&self.core.run_state);
                if rs.active_run_id == Some(run_id) {
                    rs.thread = Some(handle);
                }
                Ok(RunHandleVO {
                    run_id,
                    state: PipelineStage::Validating,
                    input_path: request.input_path,
                    queued: false,
                    output_path: Some(paths.output_path),
                })
            }
            Err(err) => {
                let mut rs = lock_unpoisoned(&self.core.run_state);
                rs.last_run_id = prev_last_run_id;
                rs.last_request = prev_last_request;
                rs.last_paths = prev_last_paths;
                rs.last_result = prev_last_result;
                rs.state = prev_state;
                rs.last_snapshot = prev_last_snapshot;
                rs.budget_stage = None;
                rs.active_run_id = None;
                rs.thread = None;
                drop(rs);
                lock_unpoisoned(&self.core.cancel_tokens).remove(&run_id);
                self.core.progress_service.reset(run_id);
                self.core.evidence.flush(run_id);
                Err(SystemDomainError::Io(format!(
                    "failed to spawn worker thread: {err}"
                )))
            }
        }
    }

    /// Return the current state for the active or most recent run.
    #[must_use]
    pub fn get_state(&self, run_id: Option<Uuid>) -> PipelineStage {
        let rs = lock_unpoisoned(&self.core.run_state);
        if let Some(id) = run_id
            && rs.active_run_id != Some(id)
            && rs.last_run_id != Some(id)
        {
            return PipelineStage::Idle;
        }
        rs.state
    }

    /// Return the most recent monotonic progress snapshot.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError` when the run is unknown or snapshot is unavailable.
    pub fn get_progress(
        &self,
        run_id: Option<Uuid>,
    ) -> Result<ProgressSnapshotVO, SystemDomainError> {
        let rs = lock_unpoisoned(&self.core.run_state);
        match &rs.last_snapshot {
            None => {
                if rs.last_run_id.is_some() {
                    return Err(CommonDomainError::PipelineState(PipelineStateError::new(
                        "Progress snapshot unavailable",
                    ))
                    .into());
                }
                let idle_id = Uuid::new();
                Ok(self.core.progress_service.snapshot(
                    idle_id,
                    PipelineProgress::new(PipelineStage::Idle, 0, 0, ""),
                ))
            }
            Some(snap) => {
                if run_id.is_none() || run_id == Some(snap.run_id) {
                    Ok(snap.clone())
                } else {
                    Err(SystemDomainError::UnknownRun(
                        run_id.map_or_else(String::new, |id| id.to_string()),
                    ))
                }
            }
        }
    }

    /// Signal cancellation and propagate it to the active or queued job.
    #[must_use]
    pub fn cancel_render(&self, run_id: Option<Uuid>) -> bool {
        let mut rs = lock_unpoisoned(&self.core.run_state);
        if let Some(target_id) = run_id
            && let Some(pos) = rs.queue.iter().position(|job| job.run_id == target_id)
        {
            rs.queue.remove(pos);
            self.core
                .logging
                .info(&format!("cancelled queued job {target_id}"));
            return true;
        }
        let Some(active_id) = rs.active_run_id else {
            return false;
        };
        if let Some(target_id) = run_id
            && target_id != active_id
        {
            return false;
        }
        if let Some(token) = lock_unpoisoned(&self.core.cancel_tokens).get(&active_id) {
            token.store(true, Ordering::SeqCst);
        }
        let _cancel_guard = lock_unpoisoned(&self.core.cancel_sync);
        drop(rs);
        let _ = self.core.pipeline.cancel();
        true
    }

    /// Return terminal evidence for the requested or most recent run.
    #[must_use]
    pub fn get_run_result(&self, run_id: Option<Uuid>) -> Option<RunResultVO> {
        let rs = lock_unpoisoned(&self.core.run_state);
        match run_id {
            Some(id) => rs.results.get(&id).cloned(),
            None => rs.last_result.clone(),
        }
    }

    /// Return all runs — queued, active, and terminal — newest first.
    #[must_use]
    pub fn list_runs(&self) -> Vec<ListRunsItemVO> {
        let mut items = scan_terminal_runs();
        items.extend(self.queue_snapshot());
        {
            let rs = lock_unpoisoned(&self.core.run_state);
            if let Some(active_id) = rs.active_run_id
                && rs.last_paths.is_some()
            {
                let input_path = rs
                    .last_request
                    .as_ref()
                    .map_or_else(|| "unknown".to_owned(), |r| r.input_path.value.clone());
                items.push(ListRunsItemVO {
                    run_id: active_id.to_string(),
                    state: rs.state.as_str().to_owned(),
                    input_path,
                    duration_s: None,
                    started_at: Some(Timestamp::now()),
                });
            }
        }
        items.sort_by(|a, b| {
            let ta = a.started_at.map_or(0.0, |t| t.epoch_seconds);
            let tb = b.started_at.map_or(0.0, |t| t.epoch_seconds);
            tb.total_cmp(&ta)
        });
        items
    }

    /// Start a clean new run using the most recent terminal request.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError` when no matching previous request exists or validation fails.
    pub fn retry_render(
        &self,
        run_id: Option<Uuid>,
        progress_callback: Option<SystemProgressCallback>,
    ) -> Result<RunHandleVO, SystemDomainError> {
        let request = {
            let rs = lock_unpoisoned(&self.core.run_state);
            let req = rs.last_request.clone();
            let last_id = rs.last_run_id;
            match req {
                Some(r) if run_id.is_none() || run_id == last_id => r,
                _ => {
                    return Err(SystemDomainError::UnknownRun(
                        run_id.map_or_else(|| "none".to_owned(), |id| id.to_string()),
                    ));
                }
            }
        };
        self.validate_input(&request)?;
        self.start_render(request, progress_callback)
    }

    /// Initialize local `.psdtimelapse` workspace with XDG symlinks.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError` if workspace initialization fails.
    pub fn init_workspace(
        &self,
        target_dir: Option<&FilePath>,
    ) -> Result<WorkspaceInitResult, SystemDomainError> {
        self.core.workspace.init_workspace(target_dir)
    }

    /// Block until `run_id` reaches a terminal result or exceeds its timeout budget.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError::Common(CommonDomainError::PipelineTimeout(..))` on timeout.
    pub fn wait_for_completion(
        &self,
        run_id: Uuid,
        timeout: Option<Duration>,
    ) -> Result<RunResultVO, SystemDomainError> {
        let bound_secs = timeout
            .map_or_else(|| self.core.stage_timeouts.total().seconds, |d| d.seconds)
            .max(0.0);
        let deadline = Instant::now() + StdDuration::from_secs_f64(bound_secs);
        let mut rs = lock_unpoisoned(&self.core.run_state);
        loop {
            if let Some(res) = rs.results.get(&run_id)
                && res.state.is_terminal()
            {
                return Ok(res.clone());
            }
            let now = Instant::now();
            if now >= deadline {
                let stage_str = rs.state.as_str().to_owned();
                return Err(
                    CommonDomainError::PipelineTimeout(PipelineTimeoutError::new(format!(
                        "Render {run_id} exceeded its {bound_secs:.0}s run budget while {stage_str}"
                    )))
                    .into(),
                );
            }
            let wait_slice = (deadline - now).min(StdDuration::from_millis(50));
            let (guard, _) = match self.core.done_condvar.wait_timeout(rs, wait_slice) {
                Ok(pair) => pair,
                Err(poisoned) => poisoned.into_inner(),
            };
            rs = guard;
        }
    }

    fn queue_snapshot(&self) -> Vec<ListRunsItemVO> {
        let rs = lock_unpoisoned(&self.core.run_state);
        rs.queue
            .iter()
            .map(|job| ListRunsItemVO {
                run_id: job.run_id.to_string(),
                state: "queued".to_owned(),
                input_path: job.request.input_path.value.clone(),
                duration_s: None,
                started_at: Some(job.queued_at),
            })
            .collect()
    }

    fn validate_input(&self, request: &RenderRequestVO) -> Result<(), SystemDomainError> {
        match self.core.workspace.validate_input(request) {
            Ok(_) => Ok(()),
            Err(SystemDomainError::InputNotFound(msg)) => Err(SystemControllerError::new(
                SystemErrorCode::InputMissing,
                MessageVO::new(msg),
                PipelineStage::Validating,
            )
            .into()),
            Err(SystemDomainError::Validation(msg)) => Err(SystemControllerError::new(
                SystemErrorCode::InputUnsupported,
                MessageVO::new(msg),
                PipelineStage::Validating,
            )
            .into()),
            Err(other) => Err(SystemControllerError::new(
                SystemErrorCode::InputMissing,
                MessageVO::new(other.to_string()),
                PipelineStage::Validating,
            )
            .into()),
        }
    }

    fn execute_run(core: Arc<OrchestratorCore>, spec: RunThreadSpec) {
        let RunThreadSpec {
            run_id,
            request,
            paths,
            config,
            progress_callback,
            cancel_token,
            request_id,
        } = spec;
        let started_at = Timestamp::now();
        let run_fn = || {
            let ctx = RunAttemptContext {
                run_id,
                request: &request,
                paths: &paths,
                config: &config,
                started_at,
                progress_callback: progress_callback.as_ref(),
            };
            if cancel_token.load(Ordering::SeqCst) {
                Self::finish_cancelled(&core, &ctx, "Sequential render cancelled");
                return;
            }

            let mut prepared_req = request.clone();
            prepared_req.output_path = Some(paths.output_path.clone());
            prepared_req.workspace_path = Some(paths.workspace_path.clone());

            let core_for_cb = Arc::clone(&core);
            let cb_for_emit = progress_callback.clone();
            let pipeline_cb: PipelineProgressCallback =
                Arc::new(move |progress: PipelineProgress| {
                    Self::emit_progress(&core_for_cb, run_id, progress, cb_for_emit.as_ref());
                });

            // Wait for any in-flight pipeline.cancel() from a prior run to complete
            // before starting this run's pipeline.render().
            drop(lock_unpoisoned(&core.cancel_sync));

            match core.pipeline.render(run_id, &prepared_req, pipeline_cb) {
                Ok(pipeline_res) => {
                    if cancel_token.load(Ordering::SeqCst) {
                        Self::finish_cancelled(&core, &ctx, "Sequential render cancelled");
                        return;
                    }
                    let ended_at = Timestamp::now();
                    let elapsed = (ended_at.epoch_seconds - started_at.epoch_seconds).max(0.0);
                    let completed = RunResultVO {
                        run_id,
                        state: PipelineStage::Completed,
                        input_path: request.input_path.clone(),
                        video_path: Some(pipeline_res.video_path),
                        scripting_manifest_path: Some(pipeline_res.scripting_manifest_path),
                        animator_manifest_path: Some(pipeline_res.animator_manifest_path),
                        total_frames: pipeline_res.total_frames,
                        frame_rate: pipeline_res.frame_rate,
                        duration: Duration::from_seconds(elapsed),
                        started_at,
                        ended_at: Some(ended_at),
                        error: None,
                        evidence_paths: vec![paths.log_path.clone()],
                        png_sequence: pipeline_res.png_sequence,
                    };
                    Self::publish_terminal(
                        &core,
                        completed,
                        PipelineStage::Completed,
                        "Sequential render completed",
                        progress_callback.as_ref(),
                    );
                }
                Err(err) => {
                    if cancel_token.load(Ordering::SeqCst) {
                        Self::finish_cancelled(&core, &ctx, &err.to_string());
                    } else {
                        Self::finish_failed(&core, &ctx, err);
                    }
                }
            }
        };

        if request_id.is_empty() {
            run_fn();
        } else {
            with_request_id(&request_id, run_fn);
        }
    }

    fn emit_progress(
        core: &Arc<OrchestratorCore>,
        run_id: Uuid,
        progress: PipelineProgress,
        progress_callback: Option<&SystemProgressCallback>,
    ) {
        Self::guard_stage_budget(core, progress.stage);
        let snapshot = core.progress_service.snapshot(run_id, progress.clone());
        {
            let mut rs = lock_unpoisoned(&core.run_state);
            rs.state = progress.stage;
            rs.last_snapshot = Some(snapshot.clone());
        }
        core.evidence.record_progress(&snapshot);
        if let Some(cb) = progress_callback {
            cb(snapshot);
        }
    }

    fn guard_stage_budget(core: &Arc<OrchestratorCore>, stage: PipelineStage) {
        let now = Instant::now();
        let budget = core.stage_timeouts.for_stage(stage);
        let mut rs = lock_unpoisoned(&core.run_state);
        if rs.budget_stage != Some(stage) {
            rs.budget_stage = Some(stage);
            rs.stage_started_at = now;
        }
        if budget.seconds <= 0.0 {
            return;
        }
        let elapsed = now.duration_since(rs.stage_started_at).as_secs_f64();
        if elapsed > budget.seconds {
            core.logging.warning(&format!(
                "stage {} exceeded its {:.0}s budget after {:.0}s",
                stage.as_str(),
                budget.seconds,
                elapsed
            ));
        }
    }

    fn finish_cancelled(core: &Arc<OrchestratorCore>, ctx: &RunAttemptContext<'_>, detail: &str) {
        Self::finish_with_error(
            core,
            ctx,
            RunErrorVO {
                code: SystemErrorCode::CanceledByCaller,
                message: MessageVO::new(detail),
                stage: PipelineStage::Cancelled,
            },
            PipelineStage::Cancelled,
            "Render cancelled",
        );
    }

    fn finish_failed(
        core: &Arc<OrchestratorCore>,
        ctx: &RunAttemptContext<'_>,
        err: SystemDomainError,
    ) {
        let current_stage = lock_unpoisoned(&core.run_state).state;
        let (code, stage, msg) = match &err {
            SystemDomainError::Controller(ctrl) => (ctrl.code, ctrl.stage, ctrl.message.clone()),
            other => (
                Self::error_code_for_stage(current_stage),
                current_stage,
                MessageVO::new(other.to_string()),
            ),
        };
        let summary = msg.value.clone();
        Self::finish_with_error(
            core,
            ctx,
            RunErrorVO {
                code,
                message: msg,
                stage,
            },
            PipelineStage::Failed,
            &summary,
        );
    }

    fn finish_with_error(
        core: &Arc<OrchestratorCore>,
        ctx: &RunAttemptContext<'_>,
        error: RunErrorVO,
        terminal_stage: PipelineStage,
        summary: &str,
    ) {
        Self::cleanup_partial(core, ctx.run_id, ctx.paths, ctx.config, error.stage);
        let ended_at = Timestamp::now();
        let elapsed = (ended_at.epoch_seconds - ctx.started_at.epoch_seconds).max(0.0);
        let result = RunResultVO {
            run_id: ctx.run_id,
            state: terminal_stage,
            input_path: ctx.request.input_path.clone(),
            video_path: None,
            scripting_manifest_path: None,
            animator_manifest_path: None,
            total_frames: Default::default(),
            frame_rate: Default::default(),
            duration: Duration::from_seconds(elapsed),
            started_at: ctx.started_at,
            ended_at: Some(ended_at),
            error: Some(error.clone()),
            evidence_paths: vec![ctx.paths.log_path.clone()],
            png_sequence: ctx.request.png_sequence,
        };
        core.evidence.record_error(
            ctx.run_id,
            &error.message,
            error.code.as_str(),
            error.stage.as_str(),
        );
        Self::publish_terminal(core, result, terminal_stage, summary, ctx.progress_callback);
    }

    fn cleanup_partial(
        core: &Arc<OrchestratorCore>,
        run_id: Uuid,
        paths: &RunPathsVO,
        config: &SystemConfigVO,
        stage: PipelineStage,
    ) {
        if !config.cleanup_on_failure {
            return;
        }
        if let Err(err) = core.workspace.cleanup(paths, false) {
            core.logging.error(&format!(
                "cleanup failed for run {run_id} at {}: {err}",
                paths.output_path.value
            ));
            core.evidence.record_error(
                run_id,
                &MessageVO::new(format!("Cleanup failed: {err}")),
                SystemErrorCode::CleanupFailed.as_str(),
                stage.as_str(),
            );
        }
    }

    fn publish_terminal(
        core: &Arc<OrchestratorCore>,
        result: RunResultVO,
        stage: PipelineStage,
        message: &str,
        progress_callback: Option<&SystemProgressCallback>,
    ) {
        let snapshot = core
            .progress_service
            .snapshot(result.run_id, PipelineProgress::new(stage, 0, 0, message));
        core.evidence.record_progress(&snapshot);
        core.evidence.flush(result.run_id);
        core.progress_service.reset(result.run_id);
        lock_unpoisoned(&core.cancel_tokens).remove(&result.run_id);

        let queued_cb = {
            let mut rs = lock_unpoisoned(&core.run_state);
            rs.state = stage;
            rs.last_snapshot = Some(snapshot.clone());
            rs.last_result = Some(result.clone());
            rs.results.insert(result.run_id, result.clone());
            rs.active_run_id = None;
            rs.thread = None;
            Self::drain_queue(core, &mut rs)
        };
        core.done_condvar.notify_all();
        if let Some(cb) = progress_callback {
            cb(snapshot);
        }
        if let Some((cb, initial_snap)) = queued_cb {
            cb(initial_snap);
        }
    }

    fn activate_run_state(
        core: &Arc<OrchestratorCore>,
        rs: &mut RunState,
        run_id: Uuid,
        request: &RenderRequestVO,
        paths: &RunPathsVO,
    ) -> (ProgressSnapshotVO, Arc<AtomicBool>) {
        let cancel_token = Arc::new(AtomicBool::new(false));
        lock_unpoisoned(&core.cancel_tokens).insert(run_id, Arc::clone(&cancel_token));
        rs.active_run_id = Some(run_id);
        rs.last_run_id = Some(run_id);
        rs.last_request = Some(request.clone());
        rs.last_paths = Some(paths.clone());
        rs.last_result = None;
        rs.state = PipelineStage::Validating;
        rs.stage_started_at = Instant::now();
        rs.budget_stage = Some(PipelineStage::Validating);
        let initial_snap = core.progress_service.snapshot(
            run_id,
            PipelineProgress::new(PipelineStage::Validating, 0, 0, "Validating PSD input"),
        );
        rs.last_snapshot = Some(initial_snap.clone());
        (initial_snap, cancel_token)
    }

    fn spawn_run_thread(
        core: Arc<OrchestratorCore>,
        spec: RunThreadSpec,
    ) -> Result<thread::JoinHandle<()>, String> {
        let run_id = spec.run_id;
        thread::Builder::new()
            .name(format!("psd-timelapse-{run_id}"))
            .spawn(move || Self::execute_run(core, spec))
            .map_err(|err| err.to_string())
    }

    fn record_queued_failure(
        core: &Arc<OrchestratorCore>,
        rs: &mut RunState,
        job: &QueuedJobVO,
        code: SystemErrorCode,
        message: String,
    ) {
        let now = Timestamp::now();
        let result = RunResultVO {
            run_id: job.run_id,
            state: PipelineStage::Failed,
            input_path: job.request.input_path.clone(),
            video_path: None,
            scripting_manifest_path: None,
            animator_manifest_path: None,
            total_frames: Default::default(),
            frame_rate: Default::default(),
            duration: Duration::from_seconds(0.0),
            started_at: now,
            ended_at: Some(now),
            error: Some(RunErrorVO {
                code,
                message: MessageVO::new(message),
                stage: PipelineStage::Validating,
            }),
            evidence_paths: Vec::new(),
            png_sequence: job.request.png_sequence,
        };
        rs.last_run_id = Some(job.run_id);
        rs.last_request = Some(job.request.clone());
        rs.last_result = Some(result.clone());
        rs.results.insert(job.run_id, result);
        rs.state = PipelineStage::Failed;
        rs.active_run_id = None;
        rs.thread = None;
        rs.budget_stage = None;
        core.progress_service.reset(job.run_id);
        core.done_condvar.notify_all();
    }

    fn drain_queue(
        core: &Arc<OrchestratorCore>,
        rs: &mut RunState,
    ) -> Option<(SystemProgressCallback, ProgressSnapshotVO)> {
        while let Some(job) = rs.queue.pop_front() {
            let Ok(config) = core.configuration.load().map_err(|err| {
                let msg = format!("queued job {} failed config load: {err}", job.run_id);
                core.logging.warning(&msg);
                Self::record_queued_failure(core, rs, &job, SystemErrorCode::ConfigInvalid, msg);
            }) else {
                continue;
            };
            let Ok(paths) = core
                .workspace
                .prepare(job.run_id, &job.request, &config)
                .map_err(|err| {
                    let msg = format!(
                        "queued job {} failed workspace preparation: {err}",
                        job.run_id
                    );
                    core.logging.warning(&msg);
                    Self::record_queued_failure(
                        core,
                        rs,
                        &job,
                        SystemErrorCode::OutputUnavailable,
                        msg,
                    );
                })
            else {
                continue;
            };
            if let Err(err) = core.evidence.initialize(&paths) {
                let msg = format!(
                    "queued job {} failed evidence initialization: {err}",
                    job.run_id
                );
                core.logging.warning(&msg);
                Self::record_queued_failure(
                    core,
                    rs,
                    &job,
                    SystemErrorCode::OutputUnavailable,
                    msg,
                );
                continue;
            }
            let (initial_snap, cancel_token) =
                Self::activate_run_state(core, rs, job.run_id, &job.request, &paths);
            core.evidence.record_progress(&initial_snap);

            let run_id = job.run_id;
            let cb_for_initial = job.progress_callback.clone();
            let spec = RunThreadSpec {
                run_id,
                request: job.request.clone(),
                paths,
                config,
                progress_callback: job.progress_callback.clone(),
                cancel_token,
                request_id: current_request_id(),
            };
            match Self::spawn_run_thread(Arc::clone(core), spec) {
                Ok(handle) => {
                    rs.thread = Some(handle);
                    return cb_for_initial.map(|cb| (cb, initial_snap));
                }
                Err(err) => {
                    let msg = format!("queued job {run_id} failed to start thread: {err}");
                    core.logging.error(&msg);
                    lock_unpoisoned(&core.cancel_tokens).remove(&run_id);
                    core.evidence.flush(run_id);
                    Self::record_queued_failure(
                        core,
                        rs,
                        &job,
                        SystemErrorCode::EncodingFailed,
                        msg,
                    );
                }
            }
        }
        None
    }

    const fn error_code_for_stage(stage: PipelineStage) -> SystemErrorCode {
        match stage {
            PipelineStage::Validating => SystemErrorCode::ValidationFailed,
            PipelineStage::Planning => SystemErrorCode::PlanningFailed,
            PipelineStage::Animating => SystemErrorCode::AnimationFailed,
            PipelineStage::Compositing => SystemErrorCode::CompositingFailed,
            PipelineStage::Encoding
            | PipelineStage::Idle
            | PipelineStage::Queued
            | PipelineStage::Completed
            | PipelineStage::Failed
            | PipelineStage::Cancelled => SystemErrorCode::EncodingFailed,
        }
    }
}
