//! Request/response envelope value objects for `ISystemAggregate` (AES402).

use std::fmt;

use psd_shared::taxonomy_common_vo::{Duration, FilePath, Uuid};
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use serde::{Deserialize, Serialize};

use crate::taxonomy_system_vo::{
    ListRunsItemVO, ProgressSnapshotVO, RenderRequestVO, RunHandleVO, RunResultVO, SystemConfigVO,
    SystemProgressCallback, WorkspaceInitResult,
};

/// Request verbs the System aggregate dispatches on (AES402).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum SystemOperationVO {
    /// Load validated local configuration.
    LoadConfig,
    /// Accept and start (or queue) a PSD render request.
    StartRender,
    /// Retry the most recent render request.
    RetryRender,
    /// Query current pipeline stage.
    GetState,
    /// Query most recent monotonic progress snapshot.
    GetProgress,
    /// Cancel active or queued render.
    CancelRender,
    /// Fetch terminal result for a run.
    GetRunResult,
    /// Block until a run reaches a terminal state or times out.
    WaitForCompletion,
    /// Initialize `.psdtimelapse` and `.venv` symlinks in a target directory.
    InitWorkspace,
    /// List queued, active, and terminal runs.
    ListRuns,
    /// Return queued jobs count/snapshot.
    GetQueuedCount,
}

/// One requested System verb and its operands.
#[derive(Clone)]
pub struct SystemRequestVO {
    /// Requested operation.
    pub operation: SystemOperationVO,
    /// Render request payload for `StartRender`.
    pub request: Option<RenderRequestVO>,
    /// Target run identity for run-scoped operations.
    pub run_id: Option<Uuid>,
    /// Target directory for `InitWorkspace`.
    pub target_dir: Option<FilePath>,
    /// Optional timeout override for `WaitForCompletion`.
    pub timeout: Option<Duration>,
    /// Optional progress callback for `StartRender` / `RetryRender`.
    pub progress_callback: Option<SystemProgressCallback>,
}

impl Default for SystemRequestVO {
    fn default() -> Self {
        Self {
            operation: SystemOperationVO::LoadConfig,
            request: None,
            run_id: None,
            target_dir: None,
            timeout: None,
            progress_callback: None,
        }
    }
}

impl fmt::Debug for SystemRequestVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.debug_struct("SystemRequestVO")
            .field("operation", &self.operation)
            .field("request", &self.request)
            .field("run_id", &self.run_id)
            .field("target_dir", &self.target_dir)
            .field("timeout", &self.timeout)
            .field(
                "progress_callback",
                &self.progress_callback.as_ref().map(|_| "<callback>"),
            )
            .finish()
    }
}

impl SystemRequestVO {
    /// Build a `LoadConfig` request.
    #[must_use]
    pub fn load_config() -> Self {
        Self::default()
    }

    /// Build a `StartRender` request.
    #[must_use]
    pub fn start_render(req: RenderRequestVO, cb: Option<SystemProgressCallback>) -> Self {
        Self {
            operation: SystemOperationVO::StartRender,
            request: Some(req),
            progress_callback: cb,
            ..Self::default()
        }
    }

    /// Build a `RetryRender` request.
    #[must_use]
    pub fn retry_render(run_id: Option<Uuid>, cb: Option<SystemProgressCallback>) -> Self {
        Self {
            operation: SystemOperationVO::RetryRender,
            run_id,
            progress_callback: cb,
            ..Self::default()
        }
    }

    /// Build a `GetProgress` request.
    #[must_use]
    pub fn get_progress(run_id: Option<Uuid>) -> Self {
        Self {
            operation: SystemOperationVO::GetProgress,
            run_id,
            ..Self::default()
        }
    }

    /// Build a `GetRunResult` request.
    #[must_use]
    pub fn get_run_result(run_id: Option<Uuid>) -> Self {
        Self {
            operation: SystemOperationVO::GetRunResult,
            run_id,
            ..Self::default()
        }
    }

    /// Build a `WaitForCompletion` request.
    #[must_use]
    pub fn wait_for_completion(run_id: Uuid) -> Self {
        Self {
            operation: SystemOperationVO::WaitForCompletion,
            run_id: Some(run_id),
            ..Self::default()
        }
    }

    /// Build a `WaitForCompletion` request with an explicit timeout budget.
    #[must_use]
    pub fn wait_for_completion_with_timeout(run_id: Uuid, timeout: Duration) -> Self {
        Self {
            operation: SystemOperationVO::WaitForCompletion,
            run_id: Some(run_id),
            timeout: Some(timeout),
            ..Self::default()
        }
    }

    /// Build a `GetState` request.
    #[must_use]
    pub fn get_state(run_id: Option<Uuid>) -> Self {
        Self {
            operation: SystemOperationVO::GetState,
            run_id,
            ..Self::default()
        }
    }

    /// Build a `CancelRender` request.
    #[must_use]
    pub fn cancel_render(run_id: Option<Uuid>) -> Self {
        Self {
            operation: SystemOperationVO::CancelRender,
            run_id,
            ..Self::default()
        }
    }

    /// Build an `InitWorkspace` request.
    #[must_use]
    pub fn init_workspace(target_dir: Option<FilePath>) -> Self {
        Self {
            operation: SystemOperationVO::InitWorkspace,
            target_dir,
            ..Self::default()
        }
    }

    /// Build a `ListRuns` request.
    #[must_use]
    pub fn list_runs() -> Self {
        Self {
            operation: SystemOperationVO::ListRuns,
            ..Self::default()
        }
    }

    /// Build a `GetQueuedCount` request.
    #[must_use]
    pub fn get_queued_count() -> Self {
        Self {
            operation: SystemOperationVO::GetQueuedCount,
            ..Self::default()
        }
    }
}

/// Envelope wrapping the concrete value each System verb returns.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct SystemResponseVO {
    /// Operation that produced this response.
    pub operation: SystemOperationVO,
    /// Run handle for `StartRender` / `RetryRender`.
    pub handle: Option<RunHandleVO>,
    /// Pipeline stage for `GetState` / `CancelRender`.
    pub state: Option<PipelineStage>,
    /// Monotonic progress snapshot for `GetProgress`.
    pub progress: Option<ProgressSnapshotVO>,
    /// Cancellation status for `CancelRender`.
    pub cancelled: bool,
    /// Terminal run result for `GetRunResult` / `WaitForCompletion`.
    pub result: Option<RunResultVO>,
    /// Loaded configuration for `LoadConfig`.
    pub config: Option<SystemConfigVO>,
    /// Workspace initialization summary for `InitWorkspace`.
    pub workspace_init: Option<WorkspaceInitResult>,
    /// Run listing or queue snapshot for `ListRuns` / `GetQueuedCount`.
    pub runs_list: Option<Vec<ListRunsItemVO>>,
}

impl SystemResponseVO {
    /// Construct an empty response for `operation`.
    #[must_use]
    pub const fn new(operation: SystemOperationVO) -> Self {
        Self {
            operation,
            handle: None,
            state: None,
            progress: None,
            cancelled: false,
            result: None,
            config: None,
            workspace_init: None,
            runs_list: None,
        }
    }

    /// Return the number of queued jobs when `runs_list` is populated.
    #[must_use]
    pub fn queued_count(&self) -> Option<usize> {
        self.runs_list.as_ref().map(Vec::len)
    }
}
