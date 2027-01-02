//! Contract protocols for the Workspace feature.
//!
//! One file per member: every protocol class the Workspace boundary publishes
//! lives here. The aggregate hides the capabilities from the Surface; the
//! per-capability seams are injected by the orchestrator.

use std::path::Path;

use psd_shared::taxonomy_common_vo::FilePath;

use crate::taxonomy_workspace_error::WorkspaceDomainError;

/// Protocol for keeping `.psd` files out of version control.
pub trait IWorkspaceGitignoreProtocol: Send + Sync {
    /// Ensure the `.psd` and `*.psd` ignore entries exist in the `.gitignore`
    /// at `workspace_root`.
    ///
    /// Returns the `.gitignore` path plus whether anything changed on disk
    /// (`false` when both entries were already present, SA-S1-002).
    fn ensure_psd_gitignored(
        &self,
        workspace_root: &Path,
    ) -> Result<(std::path::PathBuf, bool), WorkspaceDomainError>;
}

/// Protocol for resolving the default workspace root when the request does not
/// carry one.
pub trait IWorkspaceRootProtocol: Send + Sync {
    /// Return the default workspace root path.
    fn resolve_default_root(&self) -> FilePath;
}

/// Protocol for linking the XDG data directory into the workspace.
pub trait IWorkspacePsdProtocol: Send + Sync {
    /// Create a symlink from the XDG data directory to the workspace root,
    /// creating the data directory first so the link never dangles (SA-S4-004).
    ///
    /// Returns the symlink path plus whether it was newly created (`false`
    /// when an entry already existed, SA-S1-002).
    fn link_xdg_data(
        &self,
        workspace_root: &Path,
    ) -> Result<(std::path::PathBuf, bool), WorkspaceDomainError>;
}
