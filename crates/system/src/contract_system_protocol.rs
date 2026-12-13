//! Protocols for local System controller support services and pipeline execution.

use std::sync::Arc;

use psd_shared::taxonomy_common_vo::{FilePath, Uuid};
use psd_shared::taxonomy_pipeline_state_vo::PipelineProgress;

use crate::taxonomy_system_error::SystemDomainError;
use crate::taxonomy_system_vo::{
    MessageVO, ProgressSnapshotVO, RenderRequestVO, RunPathsVO, SystemConfigVO,
    SystemPipelineResultVO, ToggleVO, WorkspaceInitResult,
};

/// Load validated local P0 controller configuration.
pub trait ISystemConfigurationProtocol: Send + Sync {
    /// Return the current validated System configuration.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError::Configuration` when discovery, parsing, or validation fails.
    fn load(&self) -> Result<SystemConfigVO, SystemDomainError>;
}

/// Validate inputs and manage one run's local workspace.
pub trait ISystemWorkspaceProtocol: Send + Sync {
    /// Validate that a requested PSD exists and is supported.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError::InputNotFound` or `SystemDomainError::Validation` on invalid input.
    fn validate_input(&self, request: &RenderRequestVO) -> Result<ToggleVO, SystemDomainError>;

    /// Create and return concrete output, workspace, and log paths.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError::Io` when directories cannot be provisioned.
    fn prepare(
        &self,
        run_id: Uuid,
        request: &RenderRequestVO,
        config: &SystemConfigVO,
    ) -> Result<RunPathsVO, SystemDomainError>;

    /// Remove temporary and unsuccessful output artifacts.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError::Io` if cleanup encounters an unrecoverable error.
    fn cleanup(
        &self,
        paths: &RunPathsVO,
        preserve_debug: bool,
    ) -> Result<ToggleVO, SystemDomainError>;

    /// Initialize local `.psdtimelapse` directory with XDG symlinks.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError::Io` if workspace initialization fails.
    fn init_workspace(
        &self,
        target_dir: Option<&FilePath>,
    ) -> Result<WorkspaceInitResult, SystemDomainError>;
}

/// Aggregate downstream progress into one monotonic run snapshot.
pub trait ISystemProgressProtocol: Send + Sync {
    /// Return a monotonic System progress snapshot.
    fn snapshot(&self, run_id: Uuid, progress: PipelineProgress) -> ProgressSnapshotVO;

    /// Forget monotonic tracking for one finished run identity.
    fn reset(&self, run_id: Uuid);
}

/// Persist structured local lifecycle evidence for one run.
pub trait ISystemEvidenceProtocol: Send + Sync {
    /// Create the run evidence destination.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError::Io` when the evidence file cannot be created.
    fn initialize(&self, paths: &RunPathsVO) -> Result<ToggleVO, SystemDomainError>;

    /// Persist one lifecycle/progress record.
    fn record_progress(&self, snapshot: &ProgressSnapshotVO) -> ToggleVO;

    /// Persist one failure or cancellation record with code/stage context.
    fn record_error(&self, run_id: Uuid, message: &MessageVO, code: &str, stage: &str) -> ToggleVO;

    /// Return the local evidence path for a run, if known.
    fn log_path(&self, run_id: Uuid) -> Option<FilePath>;

    /// Write out and release one run's evidence destination at terminal state.
    fn flush(&self, run_id: Uuid) -> ToggleVO;
}

/// Append level-filtered records to the app log, never to a stream.
pub trait ISystemLoggingProtocol: Send + Sync {
    /// Write one record at DEBUG level.
    fn debug(&self, message: &str);

    /// Write one record at INFO level.
    fn info(&self, message: &str);

    /// Write one record at WARNING level.
    fn warning(&self, message: &str);

    /// Write one record at ERROR level.
    fn error(&self, message: &str);
}

/// Callback invoked by downstream pipeline stages to report progress.
pub type PipelineProgressCallback = Arc<dyn Fn(PipelineProgress) + Send + Sync>;

/// Boundary between the System controller and a concrete pipeline executor.
pub trait ISystemPipelineProtocol: Send + Sync {
    /// Return whether the downstream pipeline is active.
    fn active(&self) -> bool;

    /// Execute one render and adapt its result to System taxonomy.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError` when preparation, compositing, or encoding fails.
    fn render(
        &self,
        run_id: Uuid,
        request: &RenderRequestVO,
        progress_callback: PipelineProgressCallback,
    ) -> Result<SystemPipelineResultVO, SystemDomainError>;

    /// Request cancellation from the active downstream pipeline.
    fn cancel(&self) -> ToggleVO;
}
