//! Process-launch behavior shared by EffectCraft callers.

use psd_compositor::utility_effectcraft_spawn::{EFFECTCRAFT_CLI_NOT_FOUND, spawn_effectcraft};
use std::process::{Command, Stdio};

#[test]
fn missing_executable_reports_shared_hint() {
    let directory = tempfile::tempdir().unwrap();
    let error = spawn_effectcraft(&mut Command::new(directory.path().join("missing-cli")))
        .expect_err("missing binary should fail to spawn");
    assert_eq!(error.kind(), std::io::ErrorKind::NotFound);
    assert_eq!(error.to_string(), EFFECTCRAFT_CLI_NOT_FOUND);
}

#[cfg(unix)]
#[test]
fn spawn_preserves_arguments_streams_and_exit_status() {
    let mut command = Command::new("/bin/sh");
    command
        .args([
            "-c",
            "printf '%s' \"$1\"; printf error >&2; exit 7",
            "sh",
            "hello world",
        ])
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped());
    let output = spawn_effectcraft(&mut command)
        .unwrap()
        .wait_with_output()
        .unwrap();
    assert_eq!(output.status.code(), Some(7));
    assert_eq!(output.stdout, b"hello world");
    assert_eq!(output.stderr, b"error");
}

#[cfg(unix)]
#[test]
fn spawn_preserves_non_not_found_errors() {
    let directory = tempfile::tempdir().unwrap();
    let error = spawn_effectcraft(&mut Command::new(directory.path()))
        .expect_err("directory cannot be executed");
    assert_eq!(error.kind(), std::io::ErrorKind::PermissionDenied);
}
