//! Acceptance tests verifying DESIGN.md DS-CLI-001 through DS-CLI-006.
//!
//! DS-CLI-007 (job queueing) is covered in part by `job list` and omitted-`--id`
//! `job status`/`job cancel` checks below; a full queue-drain scenario requires
//! a long-running render and is tracked in BACKLOG.md.
//!
//! Uses `env!("CARGO_BIN_EXE_psd-timelapse")` (the test-harness-provided
//! binary path) directly so each case can assert the real process exit code.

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

/// DS-CLI-001/002: usage-error edge cases exit 2 with a stable message.
#[test]
fn ds_cli_001_002_usage_edge_cases_exit_2() {
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");

    let cases: &[&[&str]] = &[
        &["render", "-i", "a.psd", "b.psd"],          // extra positional
        &["render"],                                  // missing input
        &["render", "-i", "foo.txt"],                 // non-.psd input
        &["render", "-i", "a.psd", "--bogus"],        // unknown flag
        &["render", "-i", "a.psd", "--cpu", "--gpu"], // conflicting flags
        &["render", "-i", "a.psd", "--black", "--white"], // conflicting bg
        &["render", "-i", "a.psd", "--config", ""],   // empty --config
        &["job", "bogus"],                            // invalid nested subcommand
        &["debug", "bogus"],                          // invalid nested subcommand
    ];
    for case in cases {
        let out = Command::new(bin)
            .args(*case)
            .output()
            .unwrap_or_else(|_| panic!("run {case:?}"));
        assert_eq!(
            out.status.code(),
            Some(2),
            "case {case:?} must exit 2 (stdout: {})",
            String::from_utf8_lossy(&out.stdout)
        );
        // Usage errors print a single prose line; `job` subcommands print
        // the JSON error envelope instead (implicit JSON mode, DS-CLI-002).
        let text = String::from_utf8_lossy(&out.stdout);
        if case[0] == "job" {
            let parsed: serde_json::Value =
                serde_json::from_slice(&out.stdout).expect("job error envelope is JSON");
            assert_eq!(parsed["ok"], false);
            assert!(parsed["error"]["code"].is_string());
            assert!(!parsed["error"]["code"].as_str().unwrap().is_empty());
            assert!(!parsed["error"]["message"].as_str().unwrap().contains('\n'));
        } else {
            assert!(
                text.trim().lines().count() == 1,
                "case {case:?} prose must be exactly one line, got: {text:?}"
            );
        }
    }

    // Unknown top-level command reports the unknown token, not a parent.
    let unknown = Command::new(bin).arg("bogus").output().expect("unknown");
    assert_eq!(unknown.status.code(), Some(2));
    let text = String::from_utf8_lossy(&unknown.stdout);
    assert!(text.contains("unknown-command: bogus"), "got: {text}");

    let nested = Command::new(bin)
        .args(["job", "bogus"])
        .output()
        .expect("nested unknown");
    assert_eq!(nested.status.code(), Some(2));
    let parsed: serde_json::Value =
        serde_json::from_slice(&nested.stdout).expect("nested error envelope is JSON");
    assert_eq!(parsed["ok"], false);
    assert_eq!(parsed["error"]["code"], "unknown-command");
    assert_eq!(parsed["error"]["message"], "bogus");

    // PSD_TIMELAPSE_CONFIG set to a bogus path must short-circuit render.
    let env_config = Command::new(bin)
        .args(["-j", "render", "-i", "a.psd"])
        .env("PSD_TIMELAPSE_CONFIG", "/no/such/config.json")
        .output()
        .expect("env config");
    assert_eq!(env_config.status.code(), Some(2));
    let parsed: serde_json::Value =
        serde_json::from_slice(&env_config.stdout).expect("env json envelope");
    assert_eq!(parsed["ok"], false);
    assert_eq!(parsed["error"]["code"], "missing-file");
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

    // DS-CLI-007 (partial): `job list` prints the (possibly empty) run table.
    let list = Command::new(bin)
        .args(["job", "list"])
        .output()
        .expect("job list");
    assert!(list.status.success());

    // DS-CLI-007: `job status` without --id reports the active (or idle) run.
    let status = Command::new(bin)
        .args(["job", "status"])
        .output()
        .expect("job status no-id");
    assert!(status.status.success());
    let parsed: serde_json::Value = serde_json::from_slice(&status.stdout).expect("status json");
    assert_eq!(parsed["state"], "idle");
    assert_eq!(parsed["percent"], 0.0);

    // DS-CLI-007: `job cancel` without --id on an empty queue returns exit 1
    // with a JSON envelope rather than a clap "missing required argument".
    let cancel = Command::new(bin)
        .args(["job", "cancel"])
        .output()
        .expect("job cancel no-id");
    assert_eq!(cancel.status.code(), Some(1));
    let parsed: serde_json::Value = serde_json::from_slice(&cancel.stdout).expect("cancel json");
    assert_eq!(parsed["ok"], false);
    assert_eq!(parsed["error"]["code"], "execution-failed");
}

#[test]
fn studio_help_parity() {
    // `studio --help` is accepted by clap (DisplayHelp) and exits 0 without
    // launching the interactive loop.
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");
    let out = Command::new(bin)
        .args(["studio", "--help"])
        .output()
        .expect("studio help");
    assert_eq!(out.status.code(), Some(0));
    let text = String::from_utf8_lossy(&out.stdout);
    assert!(
        text.contains("studio"),
        "help text should name studio: {text}"
    );
}
