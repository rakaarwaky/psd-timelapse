//! Workspace aggregate contract.
//!
//! AES402: exactly one public `execute` entry point over the feature. The
//! per-capability verbs live on the `IWorkspaceGitignoreProtocol` and
//! `IWorkspacePsdProtocol` seams (`contract_workspace_protocol.rs`); the
//! concrete orchestrator's `execute` dispatches on the request operation enum
//! and delegates to its own capabilities.

use crate::taxonomy_workspace_error::WorkspaceDomainError;
use crate::taxonomy_workspace_vo::{WorkspaceRequestVO, WorkspaceResponseVO};

/// Single entry point over the Workspace feature.
pub trait IWorkspaceAggregate: Send + Sync {
    /// Run one requested Workspace verb and return its response envelope.
    fn execute(
        &self,
        request: WorkspaceRequestVO,
    ) -> Result<WorkspaceResponseVO, WorkspaceDomainError>;
}
