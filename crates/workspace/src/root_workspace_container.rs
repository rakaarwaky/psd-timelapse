//! Dependency wiring for the Workspace main stream (AES702).
//!
//! Wires `WorkspaceOrchestrator` + `CapabilitiesWorkspaceGitignore` +
//! `CapabilitiesWorkspacePsd` + `CapabilitiesWorkspaceRoot` (matching the
//! pattern of `root_animator_container.rs`).

use std::sync::Arc;

use crate::agent_workspace_orchestrator::WorkspaceOrchestrator;
use crate::capabilities_workspace_gitignore::CapabilitiesWorkspaceGitignore;
use crate::capabilities_workspace_psd::CapabilitiesWorkspacePsd;
use crate::capabilities_workspace_root::CapabilitiesWorkspaceRoot;
use crate::contract_workspace_protocol::{
    IWorkspaceGitignoreProtocol, IWorkspacePsdProtocol, IWorkspaceRootProtocol,
};

/// Build and validate the Workspace dependency graph.
#[must_use]
pub fn build_workspace_orchestrator(
    gitignore: Option<Arc<dyn IWorkspaceGitignoreProtocol>>,
    psd: Option<Arc<dyn IWorkspacePsdProtocol>>,
    root: Option<Arc<dyn IWorkspaceRootProtocol>>,
) -> WorkspaceOrchestrator {
    let resolved_gitignore =
        gitignore.unwrap_or_else(|| Arc::new(CapabilitiesWorkspaceGitignore::new()));
    let resolved_psd = psd.unwrap_or_else(|| Arc::new(CapabilitiesWorkspacePsd::new()));
    let resolved_root = root.unwrap_or_else(|| Arc::new(CapabilitiesWorkspaceRoot::new()));
    WorkspaceOrchestrator::new(resolved_gitignore, resolved_psd, resolved_root)
}

/// Own the concrete dependencies for the Workspace main stream.
pub struct WorkspaceContainer {
    orchestrator: WorkspaceOrchestrator,
}

impl WorkspaceContainer {
    /// Wire the default production Workspace capabilities into one `WorkspaceOrchestrator`.
    #[must_use]
    pub fn new() -> Self {
        Self {
            orchestrator: build_workspace_orchestrator(None, None, None),
        }
    }

    /// Return the wired `WorkspaceOrchestrator` agent.
    #[must_use]
    pub fn orchestrator(&self) -> &WorkspaceOrchestrator {
        &self.orchestrator
    }
}

impl Default for WorkspaceContainer {
    fn default() -> Self {
        Self::new()
    }
}
