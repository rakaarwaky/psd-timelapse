//! Unit tests for `CapabilitiesWorkspaceGitignore` (gitignore idempotency and
//! existing-entries behavior).

use std::fs;

use psd_workspace::CapabilitiesWorkspaceGitignore;
use psd_workspace::contract_workspace_protocol::IWorkspaceGitignoreProtocol;
use tempfile::tempdir;

// ─── gitignore capability: creation and content handling ────────────────────

#[test]
fn creates_gitignore_when_missing() {
    let dir = tempdir().expect("tempdir");
    let capability = CapabilitiesWorkspaceGitignore::new();
    let (path, changed) = capability
        .ensure_psd_gitignored(dir.path())
        .expect("ensure_psd_gitignored");

    assert_eq!(path, dir.path().join(".gitignore"));
    assert!(changed, "creating the file must report changed=true");
    assert_eq!(
        fs::read_to_string(&path).expect("read .gitignore"),
        ".psd\n*.psd\n"
    );
}

#[test]
fn appends_entry_with_separating_newline_when_content_lacks_trailing_newline() {
    let dir = tempdir().expect("tempdir");
    let gitignore = dir.path().join(".gitignore");
    fs::write(&gitignore, "*.mp4").expect("seed .gitignore without trailing newline");

    let (path, changed) = CapabilitiesWorkspaceGitignore::new()
        .ensure_psd_gitignored(dir.path())
        .expect("ensure_psd_gitignored");
    assert_eq!(path, gitignore);
    assert!(changed);
    assert_eq!(
        fs::read_to_string(&path).expect("read .gitignore"),
        "*.mp4\n.psd\n*.psd\n"
    );
}

#[test]
fn appends_entry_after_trailing_newline() {
    let dir = tempdir().expect("tempdir");
    let gitignore = dir.path().join(".gitignore");
    fs::write(&gitignore, "node_modules/\n").expect("seed .gitignore");

    CapabilitiesWorkspaceGitignore::new()
        .ensure_psd_gitignored(dir.path())
        .expect("ensure_psd_gitignored");
    assert_eq!(
        fs::read_to_string(&gitignore).expect("read .gitignore"),
        "node_modules/\n.psd\n*.psd\n"
    );
}

// ─── gitignore capability: idempotency and existing-entries behavior ────────

#[test]
fn is_idempotent_when_psd_entry_already_present() {
    let dir = tempdir().expect("tempdir");
    let gitignore = dir.path().join(".gitignore");
    fs::write(&gitignore, ".psd\n").expect("seed .gitignore");

    let capability = CapabilitiesWorkspaceGitignore::new();
    let (path, _) = capability
        .ensure_psd_gitignored(dir.path())
        .expect("ensure_psd_gitignored");
    let first = fs::read_to_string(&path).expect("read .gitignore");
    assert_eq!(first, ".psd\n*.psd\n");

    // Second call: no duplicate, no change, changed=false (SA-S1-002).
    let (path, changed) = capability
        .ensure_psd_gitignored(dir.path())
        .expect("ensure_psd_gitignored (2nd call)");
    assert!(!changed, "idempotent no-op must report changed=false");
    assert_eq!(
        fs::read_to_string(&path).expect("read .gitignore"),
        first,
        "second call must not modify the file"
    );
}

#[test]
fn trims_whitespace_and_indented_entries_are_recognized_as_present() {
    // The implementation trims each line before comparing, so padded
    // `.psd` entries count as already present and the file is left untouched.
    for seed in [
        "  .psd  \n  *.psd  \n",
        "\t.psd\n\t*.psd\n",
        "  .psd\n  *.psd",
    ] {
        let dir = tempdir().expect("tempdir");
        let gitignore = dir.path().join(".gitignore");
        fs::write(&gitignore, seed).expect("seed .gitignore");

        let (path, changed) = CapabilitiesWorkspaceGitignore::new()
            .ensure_psd_gitignored(dir.path())
            .expect("ensure_psd_gitignored");
        assert!(!changed, "padded entries count as present (seed {seed:?})");
        assert_eq!(
            fs::read_to_string(&path).expect("read .gitignore"),
            seed,
            "file must be left untouched for seed {seed:?}"
        );
    }
}

#[test]
fn leaves_other_existing_entries_intact() {
    let dir = tempdir().expect("tempdir");
    let gitignore = dir.path().join(".gitignore");
    fs::write(&gitignore, "target/\n*.log\n").expect("seed .gitignore");

    CapabilitiesWorkspaceGitignore::new()
        .ensure_psd_gitignored(dir.path())
        .expect("ensure_psd_gitignored");
    assert_eq!(
        fs::read_to_string(&gitignore).expect("read .gitignore"),
        "target/\n*.log\n.psd\n*.psd\n"
    );
}
