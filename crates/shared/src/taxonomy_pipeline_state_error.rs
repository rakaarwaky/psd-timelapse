//! Domain errors for pipeline state transitions.

use thiserror::Error;

use crate::taxonomy_common_vo::ErrorMessage;
use crate::taxonomy_pipeline_state_vo::PipelineStage;

/// Raised when pipeline state transitions or validations fail.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("{message}")]
pub struct PipelineStateError {
    /// Human-readable state transition error description.
    pub message: ErrorMessage,
    /// Optional pipeline stage where the error occurred.
    pub stage: Option<PipelineStage>,
}

impl PipelineStateError {
    /// Create a `PipelineStateError` with an optional `PipelineStage`.
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>, stage: Option<PipelineStage>) -> Self {
        Self {
            message: message.into(),
            stage,
        }
    }
}

/// Raised when a running sequential render pipeline is cancelled.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("{message}")]
pub struct PipelineCancelledError {
    /// Human-readable cancellation reason.
    pub message: ErrorMessage,
    /// Optional pipeline stage at which cancellation was observed.
    pub stage: Option<PipelineStage>,
}

impl PipelineCancelledError {
    /// Create a `PipelineCancelledError` with a reason message.
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self {
            message: message.into(),
            stage: None,
        }
    }

    /// Create a `PipelineCancelledError` carrying the active `PipelineStage`.
    #[must_use]
    pub fn at_stage(message: impl Into<ErrorMessage>, stage: PipelineStage) -> Self {
        Self {
            message: message.into(),
            stage: Some(stage),
        }
    }
}
