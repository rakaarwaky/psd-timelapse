//! Integration test: workspace dependency wiring (AES704).

use std::sync::Arc;

use psd_shared::taxonomy_common_vo::FilePath;
use psd_workspace::{
    IWorkspaceAggregate, WorkspaceOperationVO, WorkspaceRequestVO, build_workspace_orchestrator,
    contract_workspace_protocol::IWorkspaceRootProtocol,
};
use tempfile::tempdir;

struct StubRoot {
    root: FilePath,
}

impl IWorkspaceRootProtocol for StubRoot {
    fn resolve_default_root(&self) -> FilePath {
        self.root.clone()
    }
}

#[test]
fn integration_orchestrator_uses_injected_root_capability() {
    let dir = tempdir().expect("tempdir");
    let orchestrator = build_workspace_orchestrator(
        None,
        None,
        Some(Arc::new(StubRoot {
            root: FilePath::from(dir.path().to_path_buf()),
        })),
    );
    let response = orchestrator
        .execute(WorkspaceRequestVO::new(WorkspaceOperationVO::Gitignore))
        .expect("execute");
    assert!(response.changed);
    assert_eq!(
        response.path,
        Some(FilePath::from(dir.path().join(".gitignore")))
    );
}
