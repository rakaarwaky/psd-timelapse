//! MCP stdio transport error paths (BE-S3-007): a stray non-JSON stdout line
//! is skipped without destroying the session, and dropping the transport
//! without `close()` still kills and reaps the child.
//!
//! `McpStdioTransport::spawn` invokes `effectcraft-cli` from `PATH`; the
//! process env cannot be mutated in-test (edition 2024 + `unsafe_code`
//! forbid), so each test re-invokes itself in a child process with a fake
//! `effectcraft-cli` first on `PATH` (the same pattern as
//! `prepare_scene_mcp_stdio_errors_when_cli_absent`).

#![cfg(unix)]

use std::os::unix::fs::PermissionsExt;
use std::path::{Path, PathBuf};

const CHILD_MARKER: &str = "PSD_TRANSPORT_TEST_CHILD";
const PID_FILE_ENV: &str = "PSD_TRANSPORT_PID_FILE";

fn write_executable(path: &Path, body: &str) {
    std::fs::write(path, body).expect("write script");
    let mut perms = std::fs::metadata(path).expect("meta").permissions();
    perms.set_mode(0o755);
    std::fs::set_permissions(path, perms).expect("chmod");
}

/// Re-invoke this exact test in a child process with the fake CLI on PATH.
fn run_child_with_fake_cli(test_name: &str, mode: &str, script: &str, pid_file: Option<&Path>) {
    let dir = tempfile::tempdir().expect("tempdir");
    let fake_bin = dir.path().join("bin");
    std::fs::create_dir_all(&fake_bin).expect("bin dir");
    write_executable(&fake_bin.join("effectcraft-cli"), script);
    let path_env = format!(
        "{}:{}",
        fake_bin.display(),
        std::env::var("PATH").unwrap_or_default()
    );
    let exe = std::env::current_exe().expect("current_exe");
    let mut cmd = std::process::Command::new(exe);
    cmd.env("PATH", path_env)
        .env(CHILD_MARKER, mode)
        .args(["--exact", test_name]);
    if let Some(pid_file) = pid_file {
        cmd.env(PID_FILE_ENV, pid_file);
    }
    let status = cmd.status().expect("spawn child test");
    assert!(
        status.success(),
        "child test {test_name} ({mode}) must pass: {status}"
    );
}

#[test]
fn stray_non_json_stdout_line_is_skipped_without_breaking_the_session() {
    if std::env::var(CHILD_MARKER).as_deref() == Ok("stray") {
        let mut transport =
            psd_compositor::capabilities_compositor_effectcraft_mcp_transport::McpStdioTransport::new();
        transport.spawn().expect("spawn fake mcp child");
        // The fake server emits a stray log line before the correlated
        // response; the call must still succeed and the session stay usable.
        let result = transport
            .call("echo", serde_json::json!({}))
            .expect("call must survive a stray non-JSON line");
        assert_eq!(result.get("ok"), Some(&serde_json::json!(true)));
        let second = transport
            .call("echo", serde_json::json!({}))
            .expect("session must remain usable after the stray line");
        assert_eq!(second.get("ok"), Some(&serde_json::json!(true)));
        transport.close().expect("close");
        return;
    }
    // Fake MCP server: one stray log line, then a correlated response per
    // request line (ids 0 and 1 for the two calls).
    let script = "#!/bin/sh\n\
         printf 'stray log line that is not JSON\\n'\n\
         id=0\n\
         while IFS= read -r line; do\n\
           printf '{\"jsonrpc\":\"2.0\",\"id\":%s,\"result\":{\"content\":[{\"text\":\"{\\\\\"ok\\\\\":true}\"}]}}\\n' \"$id\"\n\
           id=$((id + 1))\n\
         done\n";
    run_child_with_fake_cli(
        "stray_non_json_stdout_line_is_skipped_without_breaking_the_session",
        "stray",
        script,
        None,
    );
}

#[test]
fn drop_without_close_kills_and_reaps_the_child() {
    if std::env::var(CHILD_MARKER).as_deref() == Ok("drop") {
        let pid_file = PathBuf::from(std::env::var(PID_FILE_ENV).expect("pid file env"));
        let mut transport =
            psd_compositor::capabilities_compositor_effectcraft_mcp_transport::McpStdioTransport::new();
        transport.spawn().expect("spawn fake mcp child");
        let mut pid = None;
        for _ in 0..200 {
            if let Ok(raw) = std::fs::read_to_string(&pid_file)
                && !raw.trim().is_empty()
            {
                pid = Some(raw.trim().to_owned());
                break;
            }
            std::thread::sleep(std::time::Duration::from_millis(20));
        }
        let pid = pid.expect("fake child pid file");
        // Drop without close(): the Drop impl must kill + reap the child.
        drop(transport);
        let alive = std::process::Command::new("kill")
            .args(["-0", &pid])
            .stderr(std::process::Stdio::null())
            .status()
            .expect("check pid");
        assert!(
            !alive.success(),
            "child {pid} must be killed when the transport is dropped"
        );
        return;
    }
    let dir = tempfile::tempdir().expect("tempdir");
    let pid_file = dir.path().join("child.pid");
    let script = format!(
        "#!/bin/sh\n\
         printf '%s\\n' \"$$\" > \"{pid_file}\"\n\
         while IFS= read -r line; do :; done\n\
         sleep 30\n",
        pid_file = pid_file.display()
    );
    run_child_with_fake_cli(
        "drop_without_close_kills_and_reaps_the_child",
        "drop",
        &script,
        Some(&pid_file),
    );
}
