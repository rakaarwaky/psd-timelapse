//! Unit tests for `CapabilitiesWorkspacePsd` (FR-WORKSPACE-002, QA-S2-003):
//! the three FRD cases plus repeated-call idempotency.
//!
//! The symlink target is `XDGPaths::data_dir()` (env-driven); each test uses
//! its own temp workspace root. Cross-process `XDG_DATA_HOME` isolation is
//! covered by the CLI `init` e2e test in `crates/cli/tests`.

use std::fs;

use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;
use psd_workspace::CapabilitiesWorkspacePsd;
use psd_workspace::contract_workspace_protocol::IWorkspacePsdProtocol;
use tempfile::tempdir;

#[test]
fn link_xdg_data_creates_symlink_in_empty_workspace() {
    let dir = tempdir().expect("tempdir");
    let (link, changed) = CapabilitiesWorkspacePsd::new()
        .link_xdg_data(dir.path())
        .expect("link_xdg_data");
    assert!(changed, "creating the link must report changed=true");
    assert_eq!(link, dir.path().join(".psd"));
    assert!(link.is_symlink(), ".psd must be a symlink");
    assert_eq!(
        fs::read_link(&link).expect("read link"),
        XDGPaths::data_dir()
    );
    // SA-S4-004: the data dir is provisioned so the link never dangles.
    assert!(XDGPaths::data_dir().is_dir(), "XDG data dir must exist");
    assert!(link.exists(), "symlink must resolve");
}

#[test]
fn link_xdg_data_is_idempotent_when_symlink_already_exists() {
    let dir = tempdir().expect("tempdir");
    let cap = CapabilitiesWorkspacePsd::new();
    let (first, changed_first) = cap.link_xdg_data(dir.path()).expect("first link");
    assert!(changed_first);
    let (second, changed_second) = cap.link_xdg_data(dir.path()).expect("second link");
    assert_eq!(first, second);
    assert!(
        !changed_second,
        "existing symlink must report changed=false (SA-S1-002)"
    );
    assert_eq!(
        fs::read_link(&second).expect("read link"),
        XDGPaths::data_dir(),
        "existing symlink must be left unchanged"
    );
}

#[test]
fn link_xdg_data_leaves_existing_regular_file_untouched() {
    let dir = tempdir().expect("tempdir");
    let existing = dir.path().join(".psd");
    fs::write(&existing, b"operator data").expect("seed regular .psd file");

    let (path, changed) = CapabilitiesWorkspacePsd::new()
        .link_xdg_data(dir.path())
        .expect("link_xdg_data");
    assert_eq!(path, existing);
    assert!(!changed, "regular file must report changed=false");
    assert!(!path.is_symlink(), "regular file must not be replaced");
    assert_eq!(
        fs::read(&existing).expect("read file"),
        b"operator data",
        "regular file content must be preserved"
    );
}
