//! Cross-cutting common domain error types.

use std::fmt;

use thiserror::Error;

use crate::taxonomy_common_vo::{Duration, ErrorMessage, FilePath};
use crate::taxonomy_pipeline_state_error::{PipelineCancelledError, PipelineStateError};

/// Base error envelope for cross-cutting domain errors.
#[derive(Debug, Clone, PartialEq, Error)]
pub enum CommonDomainError {
    /// Application or pipeline configuration is invalid.
    #[error("configuration error: {0}")]
    Configuration(#[from] ConfigurationError),

    /// Domain value object or entity validation failed.
    #[error("domain validation error: {0}")]
    DomainValidation(#[from] DomainValidationError),

    /// Required file, directory, or asset could not be found.
    #[error("resource not found: {0}")]
    ResourceNotFound(#[from] ResourceNotFoundError),

    /// Concurrent or conflicting job/pipeline is already active.
    #[error("resource conflict: {0}")]
    ResourceConflict(#[from] ResourceConflictError),

    /// Pipeline stage or process exceeded its allotted timeout.
    #[error("pipeline timeout: {0}")]
    PipelineTimeout(#[from] PipelineTimeoutError),

    /// Pipeline state transition or validation failed.
    #[error("pipeline state error: {0}")]
    PipelineState(#[from] PipelineStateError),

    /// Running sequential render pipeline was cancelled.
    #[error("pipeline cancelled: {0}")]
    PipelineCancelled(#[from] PipelineCancelledError),
}

/// Raised when application or pipeline configuration is invalid.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("{message}")]
pub struct ConfigurationError {
    /// Human-readable diagnostic message.
    pub message: ErrorMessage,
}

impl ConfigurationError {
    /// Create a new `ConfigurationError`.
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self {
            message: message.into(),
        }
    }
}

/// Raised when domain value object or entity validation fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("{message}")]
pub struct DomainValidationError {
    /// Human-readable validation failure description.
    pub message: ErrorMessage,
}

impl DomainValidationError {
    /// Create a new `DomainValidationError`.
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self {
            message: message.into(),
        }
    }
}

/// Raised when a required file, directory, or asset cannot be found.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ResourceNotFoundError {
    /// Human-readable error description.
    pub message: ErrorMessage,
    /// Optional missing resource path.
    pub path: Option<FilePath>,
}

impl ResourceNotFoundError {
    /// Create a `ResourceNotFoundError` with a message.
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self {
            message: message.into(),
            path: None,
        }
    }

    /// Create a `ResourceNotFoundError` carrying the missing `FilePath`.
    #[must_use]
    pub fn with_path(message: impl Into<ErrorMessage>, path: impl Into<FilePath>) -> Self {
        Self {
            message: message.into(),
            path: Some(path.into()),
        }
    }
}

impl fmt::Display for ResourceNotFoundError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match &self.path {
            Some(path) => write!(f, "{} ({path})", self.message),
            None => write!(f, "{}", self.message),
        }
    }
}

impl std::error::Error for ResourceNotFoundError {}

/// Raised when a concurrent or conflicting job/pipeline is already active.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("{message}")]
pub struct ResourceConflictError {
    /// Human-readable conflict description.
    pub message: ErrorMessage,
}

impl ResourceConflictError {
    /// Create a new `ResourceConflictError`.
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self {
            message: message.into(),
        }
    }
}

/// Raised when a pipeline stage or process exceeds its allotted timeout.
#[derive(Debug, Clone, PartialEq)]
pub struct PipelineTimeoutError {
    /// Human-readable timeout description.
    pub message: ErrorMessage,
    /// Optional allotted timeout duration.
    pub timeout: Option<Duration>,
}

impl PipelineTimeoutError {
    /// Create a `PipelineTimeoutError` with a message.
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self {
            message: message.into(),
            timeout: None,
        }
    }

    /// Create a `PipelineTimeoutError` carrying the exceeded `Duration`.
    #[must_use]
    pub fn with_duration(message: impl Into<ErrorMessage>, timeout: Duration) -> Self {
        Self {
            message: message.into(),
            timeout: Some(timeout),
        }
    }
}

impl fmt::Display for PipelineTimeoutError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self.timeout {
            Some(timeout) => write!(f, "{} ({}s)", self.message, timeout.seconds),
            None => write!(f, "{}", self.message),
        }
    }
}

impl std::error::Error for PipelineTimeoutError {}
