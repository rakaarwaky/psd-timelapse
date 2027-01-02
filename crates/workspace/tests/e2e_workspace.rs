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
    assert!(first.changed, "first init must report changed=true");
    assert!(
        !second.changed,
        "idempotent replay must report changed=false"
    );
    let content = fs::read_to_string(dir.path().join(".gitignore")).expect("read .gitignore");
    assert_eq!(content, ".psd\n*.psd\n");
}

#[test]
fn e2e_psd_request_links_xdg_data_and_replays_idempotently() {
    let dir = tempdir().expect("tempdir");
    let container = WorkspaceContainer::new();
    let root = FilePath::from(dir.path().to_path_buf());

    let first = container
        .orchestrator()
        .execute(
            WorkspaceRequestVO::new(WorkspaceOperationVO::Psd).with_workspace_root(root.clone()),
        )
        .expect("first psd execute");
    assert!(first.changed);
    let link = dir.path().join(".psd");
    assert!(link.is_symlink(), ".psd must be a symlink");
    let target = fs::read_link(&link).expect("read link");
    assert_eq!(
        target,
        psd_shared::taxonomy_xdg_paths_vo::XDGPaths::data_dir()
    );
    assert!(target.is_dir(), "XDG data dir must exist (SA-S4-004)");

    let second = container
        .orchestrator()
        .execute(WorkspaceRequestVO::new(WorkspaceOperationVO::Psd).with_workspace_root(root))
        .expect("second psd execute");
    assert!(!second.changed, "existing link must report changed=false");
    assert_eq!(first.path, second.path);
}
