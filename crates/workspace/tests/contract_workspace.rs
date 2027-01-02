//! Contract test: workspace protocol seams adhere to expected behavior (AES704).

use std::sync::Arc;

use psd_shared::taxonomy_common_vo::FilePath;
use psd_workspace::{
    CapabilitiesWorkspaceGitignore, CapabilitiesWorkspacePsd, CapabilitiesWorkspaceRoot,
    IWorkspaceAggregate, WorkspaceOperationVO, WorkspaceOrchestrator, WorkspaceRequestVO,
    contract_workspace_protocol::{
        IWorkspaceGitignoreProtocol, IWorkspacePsdProtocol, IWorkspaceRootProtocol,
    },
};

#[test]
fn contract_gitignore_protocol_returns_gitignore_path() {
    let dir = tempfile::tempdir().expect("tempdir");
    let (path, changed) = CapabilitiesWorkspaceGitignore::new()
        .ensure_psd_gitignored(dir.path())
        .expect("ensure_psd_gitignored");
    assert_eq!(path, dir.path().join(".gitignore"));
    assert!(changed);
}

#[test]
fn contract_root_protocol_resolves_to_process_cwd() {
    let cwd = std::env::current_dir().expect("current_dir");
    let root: FilePath = CapabilitiesWorkspaceRoot::new().resolve_default_root();
    assert_eq!(root, FilePath::from(cwd));
}

#[test]
fn contract_orchestrator_implements_aggregate_contract() {
    let _psd: Arc<dyn IWorkspacePsdProtocol> = Arc::new(CapabilitiesWorkspacePsd::new());
    let orchestrator = WorkspaceOrchestrator::new(
        Arc::new(CapabilitiesWorkspaceGitignore::new()),
        Arc::new(CapabilitiesWorkspacePsd::new()),
        Arc::new(CapabilitiesWorkspaceRoot::new()),
    );
    let aggregate: &dyn IWorkspaceAggregate = &orchestrator;
    let dir = tempfile::tempdir().expect("tempdir");
    let request = WorkspaceRequestVO::new(WorkspaceOperationVO::Gitignore)
        .with_workspace_root(FilePath::from(dir.path().to_path_buf()));
    let response = aggregate.execute(request).expect("execute");
    assert_eq!(response.operation, WorkspaceOperationVO::Gitignore);
}
