//! `psd-tui` — Surface error type.
//!
//! AES401: an `error` file carries value objects, never raw primitives, so every
//! variant wraps the shared `ErrorMessage` VO. The surface error never crosses
//! the aggregate boundary — aggregate failures keep their own error types.

use psd_shared::taxonomy_common_vo::ErrorMessage;
use thiserror::Error;

/// TUI surface error, reported as a process exit code by the command surface.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum TuiError {
    /// The command line was not understood (`tui` accepts no arguments).
    #[error("usage error: {0}")]
    Usage(ErrorMessage),

    /// The terminal could not be initialised or restored.
    #[error("tui error: {0}")]
    Terminal(ErrorMessage),

    /// The surface needs an interactive terminal and stdin or stdout is a pipe.
    #[error("tui error: {0}")]
    NotInteractive(ErrorMessage),
}

impl TuiError {
    /// Build a usage error.
    #[must_use]
    pub fn usage(message: impl Into<ErrorMessage>) -> Self {
        Self::Usage(message.into())
    }

    /// Build a terminal lifecycle error.
    #[must_use]
    pub fn terminal(message: impl Into<ErrorMessage>) -> Self {
        Self::Terminal(message.into())
    }

    /// Build a "not an interactive terminal" error.
    #[must_use]
    pub fn not_interactive(message: impl Into<ErrorMessage>) -> Self {
        Self::NotInteractive(message.into())
    }
}
