//! Agent orchestrator for the Workspace feature.
//!
//! Coordinates gitignore, psd, and root capabilities into the
//! `IWorkspaceAggregate` surface. All I/O is delegated to the injected
//! capability protocols.

use std::path::Path;
use std::sync::Arc;

use crate::contract_workspace_aggregate::IWorkspaceAggregate;
use crate::contract_workspace_protocol::{
    IWorkspaceGitignoreProtocol, IWorkspacePsdProtocol, IWorkspaceRootProtocol,
};
use crate::taxonomy_workspace_error::WorkspaceDomainError;
use crate::taxonomy_workspace_vo::{WorkspaceOperationVO, WorkspaceRequestVO, WorkspaceResponseVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Workspace orchestrator implementing the `IWorkspaceAggregate` contract.
pub struct WorkspaceOrchestrator {
    gitignore: Arc<dyn IWorkspaceGitignoreProtocol>,
    psd: Arc<dyn IWorkspacePsdProtocol>,
    root: Arc<dyn IWorkspaceRootProtocol>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IWorkspaceAggregate for WorkspaceOrchestrator {
    fn execute(
        &self,
        request: WorkspaceRequestVO,
    ) -> Result<WorkspaceResponseVO, WorkspaceDomainError> {
        let default_root = self.root.resolve_default_root();
        let workspace_root: &Path = match request.workspace_root.as_ref() {
            Some(root) => Path::new(&root.value),
            None => Path::new(&default_root.value),
        };

        match request.operation {
            WorkspaceOperationVO::Gitignore => {
                let (path, changed) = self.gitignore.ensure_psd_gitignored(workspace_root)?;
                Ok(WorkspaceResponseVO::new(WorkspaceOperationVO::Gitignore)
                    .with_path(path.into())
                    .with_changed(changed))
            }
            WorkspaceOperationVO::Psd => {
                let (path, changed) = self.psd.link_xdg_data(workspace_root)?;
                Ok(WorkspaceResponseVO::new(WorkspaceOperationVO::Psd)
                    .with_path(path.into())
                    .with_changed(changed))
            }
        }
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl WorkspaceOrchestrator {
    /// Construct a new `WorkspaceOrchestrator` from its injected subsystem
    /// protocols.
    #[must_use]
    pub fn new(
        gitignore: Arc<dyn IWorkspaceGitignoreProtocol>,
        psd: Arc<dyn IWorkspacePsdProtocol>,
        root: Arc<dyn IWorkspaceRootProtocol>,
    ) -> Self {
        Self {
            gitignore,
            psd,
            root,
        }
    }
}
