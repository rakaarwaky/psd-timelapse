//! Workspace value objects and error types.

use psd_shared::taxonomy_common_vo::{ErrorMessage, FilePath};
use serde::{Deserialize, Serialize};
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

/// Operation verbs for the Workspace feature.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum WorkspaceOperationVO {
    /// Ensure `.psd` is listed in the workspace `.gitignore`.
    Gitignore,
    /// Symlink the XDG data directory into the current working directory.
    Psd,
}

/// One requested Workspace verb and its operands.
#[derive(Debug, Clone)]
pub struct WorkspaceRequestVO {
    /// The operation to dispatch.
    pub operation: WorkspaceOperationVO,
    /// Workspace root directory (defaults to the current working directory).
    pub workspace_root: Option<FilePath>,
}

impl WorkspaceRequestVO {
    #[must_use]
    pub fn new(operation: WorkspaceOperationVO) -> Self {
        Self {
            operation,
            workspace_root: None,
        }
    }

    #[must_use]
    pub fn with_workspace_root(mut self, root: FilePath) -> Self {
        self.workspace_root = Some(root);
        self
    }
}

/// Response envelope wrapping Workspace operation results.
#[derive(Debug, Clone)]
pub struct WorkspaceResponseVO {
    /// The operation performed.
    pub operation: WorkspaceOperationVO,
    /// Path touched by the operation (gitignore file or created symlink).
    pub path: Option<FilePath>,
    /// Whether the operation changed anything on disk.
    pub changed: bool,
}

impl WorkspaceResponseVO {
    #[must_use]
    pub fn new(operation: WorkspaceOperationVO) -> Self {
        Self {
            operation,
            path: None,
            changed: false,
        }
    }

    #[must_use]
    pub fn with_path(mut self, path: FilePath) -> Self {
        self.path = Some(path);
        self
    }

    #[must_use]
    pub fn with_changed(mut self) -> Self {
        self.changed = true;
        self
    }
}
