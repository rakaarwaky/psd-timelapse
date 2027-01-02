//! Acceptance test: workspace keeps PSD inputs out of version control
//! (PR-PSD-003, D1: both the `.psd` data link and `*.psd` inputs).

use psd_workspace::CapabilitiesWorkspaceGitignore;
use psd_workspace::contract_workspace_protocol::IWorkspaceGitignoreProtocol;
use tempfile::tempdir;

#[test]
fn acceptance_psd_files_are_gitignored() {
    let dir = tempdir().expect("tempdir");
    let (path, changed) = CapabilitiesWorkspaceGitignore::new()
        .ensure_psd_gitignored(dir.path())
        .expect("ensure_psd_gitignored");
    assert!(changed);
    let content = std::fs::read_to_string(&path).expect("read .gitignore");
    for entry in [".psd", "*.psd"] {
        assert!(
            content.lines().any(|line| line.trim() == entry),
            "the workspace .gitignore must list {entry}; got {content:?}"
        );
    }
}

#[test]
fn acceptance_git_check_ignore_matches_psd_inputs() {
    let dir = tempdir().expect("tempdir");
    let git = |args: &[&str]| {
        std::process::Command::new("git")
            .args(args)
            .current_dir(dir.path())
            .output()
            .expect("run git")
    };
    assert!(git(&["init", "-q"]).status.success(), "git init");
    CapabilitiesWorkspaceGitignore::new()
        .ensure_psd_gitignored(dir.path())
        .expect("ensure_psd_gitignored");
    std::fs::write(dir.path().join("design.psd"), b"psd").expect("write input");
    let check = git(&["check-ignore", "design.psd"]);
    assert!(
        check.status.success(),
        "git check-ignore design.psd must succeed (PR-PSD-003): {}",
        String::from_utf8_lossy(&check.stderr)
    );
    // The `.psd` data-link entry is ignored as well.
    assert!(git(&["check-ignore", ".psd"]).status.success());
}
