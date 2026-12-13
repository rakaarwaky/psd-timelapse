//! Smoke tests for `psd-cli` container wiring and `psd-timelapse` binary help.

use std::process::Command;

use psd_cli::root_cli_container::CliContainer;

#[test]
fn cli_container_constructs_all_surface_commands() {
    let container = CliContainer::new();
    let _scripting = container.scripting_command();
    let _animator = container.animator_command();
    let _debug = container.debug_command();
    let _diag = container.diagnostics_command();
    let _system = container
        .system_command(None, None)
        .expect("system command");
    let _studio = container.interactive_studio().expect("interactive studio");
}

#[test]
fn binary_help_exits_zero() {
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");
    let output = Command::new(bin)
        .arg("--help")
        .output()
        .expect("run --help");
    assert!(output.status.success());
    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(stdout.contains("psd-timelapse"));
    assert!(stdout.contains("render"));
    assert!(stdout.contains("job"));
    assert!(stdout.contains("debug"));
}
