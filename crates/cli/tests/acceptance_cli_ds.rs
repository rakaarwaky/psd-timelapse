//! Acceptance tests verifying DESIGN.md DS-CLI-001 through DS-CLI-007.

use std::process::Command;

use psd_cli::root_cli_container::CliContainer;
use psd_cli::surface_cli_interactive_command::render_banner;

#[test]
fn ds_cli_001_003_004_dispatch_and_error_envelopes() {
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");

    // DS-CLI-001: Help flag exits 0
    let help = Command::new(bin).arg("-h").output().expect("help");
    assert_eq!(help.status.code(), Some(0));

    // DS-CLI-002: Missing --config file produces exit 2
    let bad_cfg = Command::new(bin)
        .args(["render", "-i", "a.psd", "--config", "/no/such/config.json"])
        .output()
        .expect("bad config");
    assert_eq!(bad_cfg.status.code(), Some(2));

    // DS-CLI-003/004: Job status with invalid UUID produces JSON envelope with usage-error
    let bad_job = Command::new(bin)
        .args(["job", "status", "--id", "not-a-uuid"])
        .output()
        .expect("bad job id");
    assert_eq!(bad_job.status.code(), Some(2));
    let parsed: serde_json::Value =
        serde_json::from_slice(&bad_job.stdout).expect("json error envelope");
    assert_eq!(parsed["ok"], false);
    assert_eq!(parsed["error"]["code"], "usage-error");
}

#[test]
fn ds_cli_005_006_interactive_studio_and_init() {
    let container = CliContainer::new();
    let mut studio = container.interactive_studio().expect("studio");
    let menu = studio.format_menu();
    assert!(menu.contains("PSD Timelapse Interactive"));
    assert!(menu.contains("1) R"));
    assert_eq!(studio.run_once("h"), Some(0));
    assert_eq!(studio.run_once("q"), None);
    assert_eq!(render_banner(35), "== PSD Timelapse Interactive ==");

    let tmp = tempfile::tempdir().expect("tempdir");
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");
    let init = Command::new(bin)
        .arg("init")
        .arg(tmp.path())
        .output()
        .expect("init");
    assert!(init.status.success());
    let parsed: serde_json::Value = serde_json::from_slice(&init.stdout).expect("init json");
    assert!(parsed.is_object());
}
