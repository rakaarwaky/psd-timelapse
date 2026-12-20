use std::process::Command;

fn run(args: &[&str]) -> std::process::Output {
    Command::new(env!("CARGO_BIN_EXE_psd-timelapse"))
        .args(args)
        .output()
        .expect("run CLI")
}

#[test]
fn init_rejects_extra_arguments() {
    let output = run(&["init", "unexpected"]);
    assert!(!output.status.success());
    assert!(String::from_utf8_lossy(&output.stderr).contains("init accepts no arguments"));
}

#[test]
fn version_flag_prints_the_crate_version() {
    let output = run(&["--version"]);
    assert!(output.status.success());
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(stderr.contains("psd-timelapse"), "stderr: {stderr}");
    assert!(stderr.contains(env!("CARGO_PKG_VERSION")), "stderr: {stderr}");
}

#[test]
fn help_and_usage_share_the_same_text() {
    let help = run(&["--help"]);
    let usage = run(&[]);
    assert!(help.status.success());
    assert!(!usage.status.success());
    assert_eq!(help.stderr, usage.stderr);
}

#[test]
fn job_run_rejects_a_missing_input() {
    let output = run(&["job", "run", "nonexistent-input-for-test.psd"]);
    assert!(!output.status.success());
    assert!(String::from_utf8_lossy(&output.stderr).contains("not an existing file"));
}

#[test]
fn job_run_help_shows_usage() {
    let output = run(&["job", "run", "--help"]);
    assert!(output.status.success());
    assert!(String::from_utf8_lossy(&output.stderr).contains("job run <input.psd>"));
}

#[test]
fn job_status_help_shows_usage() {
    let output = run(&["job", "status", "--help"]);
    assert!(output.status.success());
    assert!(String::from_utf8_lossy(&output.stderr).contains("job status <job_id>"));
}

#[test]
fn job_list_help_shows_usage() {
    let output = run(&["job", "list", "--help"]);
    assert!(output.status.success());
    assert!(String::from_utf8_lossy(&output.stderr).contains("job list"));
}

#[test]
fn job_cancel_help_shows_usage() {
    let output = run(&["job", "cancel", "--help"]);
    assert!(output.status.success());
    assert!(String::from_utf8_lossy(&output.stderr).contains("job cancel <job_id>"));
}

#[test]
fn job_status_help_via_dash_h_shows_usage() {
    let output = run(&["job", "status", "-h"]);
    assert!(output.status.success());
    assert!(String::from_utf8_lossy(&output.stderr).contains("job status <job_id>"));
}
