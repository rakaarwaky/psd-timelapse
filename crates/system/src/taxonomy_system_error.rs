//! Domain error types and machine-readable error codes for the System crate.

use std::fmt;

use psd_shared::taxonomy_common_error::{CommonDomainError, ConfigurationError};
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use serde::{Deserialize, Serialize};
use thiserror::Error;

use crate::taxonomy_system_vo::MessageVO;

/// Machine-readable P0 controller error identifiers.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "SCREAMING_SNAKE_CASE")]
pub enum SystemErrorCode {
    /// Local configuration file is missing, malformed, or violates schema/override rules.
    ConfigInvalid,
    /// Requested `.psd` input file does not exist or is not a regular file.
    InputMissing,
    /// Requested input file has an unsupported extension or invalid path.
    InputUnsupported,
    /// Another render job is currently active in the pipeline reservation.
    ActiveJobConflict,
    /// Request or input validation failed.
    ValidationFailed,
    /// Scripting/planning stage failed.
    PlanningFailed,
    /// Animation stage failed.
    AnimationFailed,
    /// Compositing stage failed.
    CompositingFailed,
    /// Video encoding or muxing stage failed.
    EncodingFailed,
    /// Render was cancelled by the caller.
    CanceledByCaller,
    /// Partial artifact cleanup failed.
    CleanupFailed,
    /// Output or workspace directory could not be prepared.
    OutputUnavailable,
}

impl SystemErrorCode {
    /// Return the canonical `SCREAMING_SNAKE_CASE` string identifier.
    #[must_use]
    pub const fn as_str(&self) -> &'static str {
        match self {
            Self::ConfigInvalid => "CONFIG_INVALID",
            Self::InputMissing => "INPUT_MISSING",
            Self::InputUnsupported => "INPUT_UNSUPPORTED",
            Self::ActiveJobConflict => "ACTIVE_JOB_CONFLICT",
            Self::ValidationFailed => "VALIDATION_FAILED",
            Self::PlanningFailed => "PLANNING_FAILED",
            Self::AnimationFailed => "ANIMATION_FAILED",
            Self::CompositingFailed => "COMPOSITING_FAILED",
            Self::EncodingFailed => "ENCODING_FAILED",
            Self::CanceledByCaller => "CANCELED_BY_CALLER",
            Self::CleanupFailed => "CLEANUP_FAILED",
            Self::OutputUnavailable => "OUTPUT_UNAVAILABLE",
        }
    }
}

impl fmt::Display for SystemErrorCode {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

/// Structured controller failure carrying stage and machine-readable code.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("{message}")]
pub struct SystemControllerError {
    /// Machine-readable error code.
    pub code: SystemErrorCode,
    /// Human-readable diagnostic message.
    pub message: MessageVO,
    /// Pipeline stage at which the failure occurred.
    pub stage: PipelineStage,
}

impl SystemControllerError {
    /// Construct a new `SystemControllerError`.
    #[must_use]
    pub fn new(code: SystemErrorCode, message: MessageVO, stage: PipelineStage) -> Self {
        Self {
            code,
            message,
            stage,
        }
    }
}

/// Unified domain error envelope for the System crate.
#[derive(Debug, Clone, PartialEq, Error)]
pub enum SystemDomainError {
    /// Structured controller failure with code and stage.
    #[error(transparent)]
    Controller(#[from] SystemControllerError),

    /// Configuration loading or validation failure.
    #[error("configuration error: {0}")]
    Configuration(#[from] ConfigurationError),

    /// Cross-cutting common domain error.
    #[error(transparent)]
    Common(#[from] CommonDomainError),

    /// Requested run identity was not found.
    #[error("unknown render run: {0}")]
    UnknownRun(String),

    /// Input file not found on disk.
    #[error("input file not found: {0}")]
    InputNotFound(String),

    /// Invalid input or request value.
    #[error("invalid value: {0}")]
    Validation(String),

    /// Filesystem or I/O failure.
    #[error("I/O error: {0}")]
    Io(String),

    /// Downstream pipeline failure.
    #[error("pipeline error: {0}")]
    Pipeline(String),
}

impl SystemDomainError {
    /// Return the canonical machine-readable [`SystemErrorCode`] for this error.
    #[must_use]
    pub const fn error_code(&self) -> SystemErrorCode {
        match self {
            Self::Controller(ctrl) => ctrl.code,
            Self::Configuration(_) | Self::Common(CommonDomainError::Configuration(_)) => {
                SystemErrorCode::ConfigInvalid
            }
            Self::Common(CommonDomainError::ResourceNotFound(_)) | Self::InputNotFound(_) => {
                SystemErrorCode::InputMissing
            }
            Self::Common(CommonDomainError::ResourceConflict(_)) => {
                SystemErrorCode::ActiveJobConflict
            }
            Self::Common(CommonDomainError::PipelineCancelled(_)) => {
                SystemErrorCode::CanceledByCaller
            }
            Self::Common(CommonDomainError::PipelineTimeout(_)) | Self::Pipeline(_) => {
                SystemErrorCode::EncodingFailed
            }
            Self::Common(
                CommonDomainError::DomainValidation(_) | CommonDomainError::PipelineState(_),
            )
            | Self::UnknownRun(_)
            | Self::Validation(_) => SystemErrorCode::ValidationFailed,
            Self::Io(_) => SystemErrorCode::OutputUnavailable,
        }
    }
}
