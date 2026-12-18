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
