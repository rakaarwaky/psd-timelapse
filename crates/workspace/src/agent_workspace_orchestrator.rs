//! Agent orchestrator for the Workspace feature.
//!
//! Coordinates gitignore and psd capabilities into the `IWorkspaceAggregate` surface.

use std::path::PathBuf;
use std::sync::Arc;

use crate::contract_workspace_aggregate::IWorkspaceAggregate;
use crate::contract_workspace_protocol::{
    IWorkspaceGitignoreProtocol, IWorkspacePsdProtocol, IWorkspaceRootProtocol,
};
use crate::taxonomy_workspace_vo::{
    WorkspaceDomainError, WorkspaceOperationVO, WorkspaceRequestVO, WorkspaceResponseVO,
};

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
        let workspace_root = request
            .workspace_root
            .as_ref()
            .map(|p| PathBuf::from(&p.value))
            .unwrap_or_else(|| self.root.resolve_default_root());

        match request.operation {
            WorkspaceOperationVO::Gitignore => {
                let path = self.gitignore.ensure_psd_gitignored(&workspace_root)?;
                Ok(WorkspaceResponseVO::new(WorkspaceOperationVO::Gitignore)
                    .with_path(path.into())
                    .with_changed())
            }
            WorkspaceOperationVO::Psd => {
                let path = self.psd.link_xdg_data(&workspace_root)?;
                Ok(WorkspaceResponseVO::new(WorkspaceOperationVO::Psd)
                    .with_path(path.into())
                    .with_changed())
            }
        }
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl WorkspaceOrchestrator {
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
