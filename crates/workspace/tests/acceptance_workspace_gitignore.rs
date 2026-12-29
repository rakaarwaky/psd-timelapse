//! Acceptance test: workspace keeps `.psd` out of version control (AES704).

use psd_workspace::CapabilitiesWorkspaceGitignore;
use psd_workspace::contract_workspace_protocol::IWorkspaceGitignoreProtocol;
use tempfile::tempdir;

#[test]
fn acceptance_psd_files_are_gitignored() {
    let dir = tempdir().expect("tempdir");
    let path = CapabilitiesWorkspaceGitignore::new()
        .ensure_psd_gitignored(dir.path())
        .expect("ensure_psd_gitignored");
    let content = std::fs::read_to_string(&path).expect("read .gitignore");
    assert!(
        content.lines().any(|line| line.trim() == ".psd"),
        "the workspace .gitignore must list .psd; got {content:?}"
    );
}
