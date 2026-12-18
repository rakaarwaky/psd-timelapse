//! Dogfood tests exercising `psd-timelapse` CLI flags, error envelopes, and diagnostics.

use std::path::PathBuf;
use std::process::Command;

fn fixture_psd() -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fx-hoodie.psd")
}

#[test]
fn unknown_command_returns_exit_2_and_json_envelope_with_flag() {
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");
    let output = Command::new(bin)
        .args(["-j", "not-a-command"])
        .output()
        .expect("run unknown command");
    assert_eq!(output.status.code(), Some(2));
    let parsed: serde_json::Value =
        serde_json::from_slice(&output.stdout).expect("valid json envelope");
    assert_eq!(parsed["ok"], serde_json::Value::Bool(false));
    assert_eq!(
        parsed["error"]["code"],
        serde_json::Value::String("unknown-command".to_owned())
    );
}

#[test]
fn missing_file_returns_exit_2() {
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");
    let output = Command::new(bin)
        .args(["render", "-i", "/nonexistent/path/missing.psd"])
        .output()
        .expect("run render missing file");
    assert_eq!(output.status.code(), Some(2));
    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(stdout.contains("missing-file"));

    // JSON mode for the same case: exit 2 with a well-formed error envelope.
    let json_output = Command::new(bin)
        .args(["-j", "render", "-i", "/nonexistent/path/missing.psd"])
        .output()
        .expect("run render missing file (json)");
    assert_eq!(json_output.status.code(), Some(2));
    let parsed: serde_json::Value =
        serde_json::from_slice(&json_output.stdout).expect("valid json envelope");
    assert_eq!(parsed["ok"], serde_json::Value::Bool(false));
    assert_eq!(
        parsed["error"]["code"],
        serde_json::Value::String("missing-file".to_owned())
    );
    assert!(
        parsed["error"]["message"]
            .as_str()
            .is_some_and(|m| m.contains("/nonexistent/path/missing.psd"))
    );
}

#[test]
fn job_list_outputs_json_array() {
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");
    let output = Command::new(bin)
        .args(["job", "list"])
        .output()
        .expect("run job list");
    assert!(output.status.success());
    let parsed: serde_json::Value = serde_json::from_slice(&output.stdout).expect("json array");
    assert!(parsed.is_array());
}

#[test]
fn scripting_validate_and_debug_inspect_succeed_on_fixture() {
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");
    let psd = fixture_psd();

    let validate = Command::new(bin)
        .arg("scripting")
        .arg("validate")
        .arg(&psd)
        .output()
        .expect("scripting validate");
    assert!(validate.status.success());
    let val_out = String::from_utf8_lossy(&validate.stdout);
    assert!(val_out.contains("Validated"));
    assert!(val_out.contains("Canvas :"));

    let inspect = Command::new(bin)
        .arg("-j")
        .arg("debug")
        .arg("inspect")
        .arg(&psd)
        .output()
        .expect("debug inspect");
    assert!(inspect.status.success());
    let parsed: serde_json::Value =
        serde_json::from_slice(&inspect.stdout).expect("inspect stdout is valid JSON");
    assert!(parsed.get("scene_size").is_some());
    assert!(parsed.get("document_rect").is_some());
}

/// `debug mockup` and `debug cursor` generate PNGs in the target directory.
#[test]
fn debug_mockup_and_cursor_generate_frames_on_fixture() {
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");
    let psd = fixture_psd();
    let tmp = tempfile::tempdir().expect("tempdir");
    let out_dir = tmp.path();

    let mockup = Command::new(bin)
        .args(["debug", "mockup"])
        .arg(&psd)
        .arg("-f")
        .arg("0")
        .arg("-o")
        .arg(out_dir.join("mockup"))
        .arg("--contact-sheet")
        .output()
        .expect("debug mockup");
    assert!(
        mockup.status.success(),
        "mockup stdout: {}",
        String::from_utf8_lossy(&mockup.stdout)
    );
    assert!(out_dir.join("mockup").join("frame-0000.png").is_file());
    assert!(out_dir.join("mockup").join("contact-sheet.png").is_file());

    let cursor = Command::new(bin)
        .args(["debug", "cursor"])
        .arg(&psd)
        .arg("-f")
        .arg("0")
        .arg("-o")
        .arg(out_dir.join("cursor"))
        .output()
        .expect("debug cursor");
    assert!(
        cursor.status.success(),
        "cursor stdout: {}",
        String::from_utf8_lossy(&cursor.stdout)
    );
    assert!(
        out_dir
            .join("cursor")
            .join("cursor-frame-0000.png")
            .is_file()
    );
}
