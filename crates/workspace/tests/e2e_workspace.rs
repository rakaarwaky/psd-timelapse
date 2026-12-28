//! End-to-end test: Workspace request lifecycle (AES704).

use std::fs;

use psd_shared::taxonomy_common_vo::FilePath;
use psd_workspace::{
    IWorkspaceAggregate, WorkspaceContainer, WorkspaceOperationVO, WorkspaceRequestVO,
};
use tempfile::tempdir;

#[test]
fn e2e_gitignore_request_then_idempotent_replay() {
    let dir = tempdir().expect("tempdir");
    let container = WorkspaceContainer::new();
    let root = FilePath::from(dir.path().to_path_buf());

    let first = container
        .orchestrator()
        .execute(
            WorkspaceRequestVO::new(WorkspaceOperationVO::Gitignore)
                .with_workspace_root(root.clone()),
        )
        .expect("first execute");
    let second = container
        .orchestrator()
        .execute(WorkspaceRequestVO::new(WorkspaceOperationVO::Gitignore).with_workspace_root(root))
        .expect("second execute");

    assert_eq!(first.path, second.path);
    let content = fs::read_to_string(dir.path().join(".gitignore")).expect("read .gitignore");
    assert_eq!(content, ".psd\n");
}
