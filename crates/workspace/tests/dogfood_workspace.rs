//! Dogfood test: drive the Workspace aggregate end to end in a real temp dir (AES704).

use psd_shared::taxonomy_common_vo::FilePath;
use psd_workspace::{
    IWorkspaceAggregate, WorkspaceContainer, WorkspaceOperationVO, WorkspaceRequestVO,
};
use tempfile::tempdir;

#[test]
fn dogfood_gitignore_request_creates_file_in_workspace_root() {
    let dir = tempdir().expect("tempdir");
    let container = WorkspaceContainer::new();
    let request = WorkspaceRequestVO::new(WorkspaceOperationVO::Gitignore)
        .with_workspace_root(FilePath::from(dir.path().to_path_buf()));

    let response = container
        .orchestrator()
        .execute(request)
        .expect("dogfood: gitignore request succeeds");
    assert_eq!(response.operation, WorkspaceOperationVO::Gitignore);
    assert!(response.changed);
    assert!(dir.path().join(".gitignore").is_file());
}
