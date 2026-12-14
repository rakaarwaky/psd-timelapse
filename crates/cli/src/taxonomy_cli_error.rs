//! Domain error types for the PSD Timelapse CLI surface.

use psd_animator::taxonomy_animator_error::AnimatorDomainError;
use psd_debug::taxonomy_debug_error::DebugDomainError;
use psd_scripting::taxonomy_scripting_error::ScriptingError;
use psd_shared::taxonomy_common_error::ConfigurationError;
use psd_shared::taxonomy_pipeline_state_error::PipelineStateError;
use psd_system::taxonomy_system_error::{
    SystemControllerError, SystemDomainError, SystemErrorCode,
};
use thiserror::Error;

use crate::taxonomy_cli_vo::CliErrorCode;

/// Unified error type for the CLI surface and binary entrypoint.
#[derive(Debug, Error)]
pub enum CliError {
    /// Command syntax or arguments are invalid.
    #[error("{0}")]
    Usage(String),

    /// Unknown or unsupported CLI command was invoked.
    #[error("unknown-command: {0}")]
    UnknownCommand(String),

    /// User-supplied path is not an existing regular file.
    #[error("{0}")]
    MissingFile(String),

    /// Input validation failed.
    #[error("{0}")]
    ValidationFailed(String),

    /// Executing a CLI command failed unexpectedly.
    #[error("{0}")]
    ExecutionFailed(String),

    /// Process was interrupted by SIGINT/SIGTERM.
    #[error("interrupted: active render cancelled")]
    Interrupted,

    /// Upstream System aggregate failure.
    #[error(transparent)]
    System(#[from] SystemDomainError),

    /// Upstream Scripting aggregate failure.
    #[error(transparent)]
    Scripting(#[from] ScriptingError),

    /// Upstream Animator aggregate failure.
    #[error(transparent)]
    Animator(#[from] AnimatorDomainError),

    /// Upstream Debug aggregate failure.
    #[error(transparent)]
    Debug(#[from] DebugDomainError),

    /// Upstream PipelineState failure.
    #[error(transparent)]
    PipelineState(#[from] PipelineStateError),

    /// Configuration loading failure.
    #[error(transparent)]
    Configuration(#[from] ConfigurationError),

    /// Filesystem or terminal I/O failure. The `io:` prefix keeps the
    /// Display stable so `clean_message`'s prefix strip works.
    #[error("io: {0}")]
    Io(#[from] std::io::Error),
}

impl CliError {
    /// Return the CLI-level error code when not overridden by a System controller code.
    #[must_use]
    pub const fn cli_code(&self) -> CliErrorCode {
        match self {
            Self::Usage(_) | Self::Configuration(_) => CliErrorCode::UsageError,
            Self::UnknownCommand(_) => CliErrorCode::UnknownCommand,
            Self::MissingFile(_) => CliErrorCode::MissingFile,
            Self::ValidationFailed(_) | Self::Scripting(ScriptingError::PsdValidation(_)) => {
                CliErrorCode::ValidationFailed
            }
            Self::Scripting(ScriptingError::FileNotFound(_)) => CliErrorCode::MissingFile,
            Self::System(SystemDomainError::InputNotFound(_)) => CliErrorCode::MissingFile,
            Self::System(SystemDomainError::Configuration(_)) => CliErrorCode::UsageError,
            Self::ExecutionFailed(_)
            | Self::Interrupted
            | Self::System(_)
            | Self::Scripting(_)
            | Self::Animator(_)
            | Self::Debug(_)
            | Self::PipelineState(_)
            | Self::Io(_) => CliErrorCode::ExecutionFailed,
        }
    }

    /// Return the underlying [`SystemErrorCode`] if this error carries a System controller fault.
    #[must_use]
    pub const fn system_code(&self) -> Option<SystemErrorCode> {
        match self {
            Self::System(SystemDomainError::Controller(SystemControllerError { code, .. })) => {
                Some(*code)
            }
            _ => None,
        }
    }

    /// Return the machine-readable code string (`SystemErrorCode` or `CliErrorCode`).
    #[must_use]
    pub fn code_str(&self) -> &'static str {
        if let Some(sys) = self.system_code() {
            return sys.as_str();
        }
        self.cli_code().as_str()
    }

    /// Return the optional pipeline stage associated with this failure.
    #[must_use]
    pub fn stage_str(&self) -> Option<&'static str> {
        match self {
            Self::System(SystemDomainError::Controller(ctrl)) => Some(ctrl.stage.as_str()),
            Self::PipelineState(err) => err.stage.map(|s| s.as_str()),
            _ => None,
        }
    }

    /// Return the human-readable message without redundant code prefix.
    ///
    /// Strips the `{code}: ` prefix that thiserror Display appends; the
    /// prefix is load-bearing (Display changes must keep it).
    #[must_use]
    pub fn clean_message(&self) -> String {
        if let Self::System(SystemDomainError::Controller(ctrl)) = self {
            return ctrl.message.value.clone();
        }
        let raw = self.to_string();
        let prefix = format!("{}: ", self.cli_code().as_str());
        raw.strip_prefix(&prefix).unwrap_or(&raw).to_owned()
    }

    /// Return the process-compatible exit code (`130`, `2`, or `1`).
    #[must_use]
    pub const fn exit_code(&self) -> i32 {
        match self {
            Self::Interrupted => 130,
            Self::Usage(_)
            | Self::UnknownCommand(_)
            | Self::MissingFile(_)
            | Self::ValidationFailed(_)
            | Self::Configuration(_)
            | Self::Scripting(ScriptingError::PsdValidation(_) | ScriptingError::FileNotFound(_))
            | Self::System(
                SystemDomainError::Configuration(_) | SystemDomainError::InputNotFound(_),
            ) => 2,
            Self::ExecutionFailed(_)
            | Self::System(_)
            | Self::Scripting(_)
            | Self::Animator(_)
            | Self::Debug(_)
            | Self::PipelineState(_)
            | Self::Io(_) => 1,
        }
    }

    /// Format the human-readable prose error line matching the Python CLI surface.
    #[must_use]
    pub fn prose_line(&self) -> String {
        match self {
            Self::Interrupted => "Interrupted: active render cancelled.".to_owned(),
            Self::UnknownCommand(_) | Self::Usage(_) | Self::Configuration(_) => {
                format!("Error: {self}")
            }
            Self::MissingFile(_)
            | Self::Scripting(ScriptingError::FileNotFound(_))
            | Self::System(SystemDomainError::InputNotFound(_)) => {
                format!("Error: missing-file - {self}")
            }
            Self::ValidationFailed(_) | Self::Scripting(ScriptingError::PsdValidation(_)) => {
                format!("Error: validation-failed - {self}")
            }
            _ => format!("Error: execution-failed - {self}"),
        }
    }
}
