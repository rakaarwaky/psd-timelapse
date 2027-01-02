//! `psd-workspace` — Domain error type for the Workspace feature.
//!
//! AES102/AES703: the error role lives in a `taxonomy_*_error` file (moved out
//! of `taxonomy_workspace_vo`, ARCH-S4-004), matching every other feature crate.

use psd_shared::taxonomy_common_vo::ErrorMessage;
use thiserror::Error;

/// Domain error for workspace operations.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Workspace error: {0}")]
pub struct WorkspaceDomainError(pub ErrorMessage);

impl WorkspaceDomainError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

impl From<ErrorMessage> for WorkspaceDomainError {
    fn from(msg: ErrorMessage) -> Self {
        Self::new(msg)
    }
}

impl From<&str> for WorkspaceDomainError {
    fn from(s: &str) -> Self {
        Self::new(ErrorMessage::new(s))
    }
}

impl From<String> for WorkspaceDomainError {
    fn from(s: String) -> Self {
        Self::new(ErrorMessage::new(s))
    }
}
