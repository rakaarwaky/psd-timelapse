//! Domain errors for pipeline state transitions.

use std::fmt;

use crate::taxonomy_common_vo::ErrorMessage;
use crate::taxonomy_pipeline_state_vo::PipelineStage;

/// Raised when pipeline state transitions or validations fail.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct PipelineStateError {
    /// Human-readable state transition error description.
    pub message: ErrorMessage,
    /// Optional pipeline stage where the error occurred.
    pub stage: Option<PipelineStage>,
}

impl PipelineStateError {
    /// Create a `PipelineStateError` with a diagnostic message.
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self {
            message: message.into(),
            stage: None,
        }
    }

    /// Create a `PipelineStateError` carrying the active `PipelineStage`.
    #[must_use]
    pub fn at_stage(message: impl Into<ErrorMessage>, stage: PipelineStage) -> Self {
        Self {
            message: message.into(),
            stage: Some(stage),
        }
    }
}

impl fmt::Display for PipelineStateError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self.stage {
            Some(stage) => write!(f, "{} [stage: {stage}]", self.message),
            None => write!(f, "{}", self.message),
        }
    }
}

impl std::error::Error for PipelineStateError {}

/// Raised when a running sequential render pipeline is cancelled.
#[derive(Debug, Clone, PartialEq, Eq)]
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

impl fmt::Display for PipelineCancelledError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self.stage {
            Some(stage) => write!(f, "{} [stage: {stage}]", self.message),
            None => write!(f, "{}", self.message),
        }
    }
}

impl std::error::Error for PipelineCancelledError {}
