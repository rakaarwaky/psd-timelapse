//! Unit tests for CLI value objects, error mapping, diagnostics, and studio helpers.

use std::fs;
use std::path::PathBuf;

use psd_cli::surface_cli_diagnostics_command::DiagnosticsCommand;
use psd_cli::surface_cli_interactive_command::{
    path_matches, remediation_hint, render_banner, render_progress_frame,
};
use psd_cli::taxonomy_cli_error::CliError;
use psd_cli::taxonomy_cli_vo::CliErrorCode;
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use psd_system::taxonomy_system_error::{
    SystemControllerError, SystemDomainError, SystemErrorCode,
};
use psd_system::taxonomy_system_vo::MessageVO;

#[test]
fn diagnostics_json_mode_detection() {
    let diag = DiagnosticsCommand::new();
    assert!(!diag.json_mode_requested(&[]));
    assert!(!diag.json_mode_requested(&["render".to_owned(), "-i".to_owned(), "a.psd".to_owned()]));
    assert!(diag.json_mode_requested(&["render".to_owned(), "-j".to_owned()]));
    assert!(diag.json_mode_requested(&[
        "debug".to_owned(),
        "inspect".to_owned(),
        "--json".to_owned()
    ]));
    assert!(diag.json_mode_requested(&["job".to_owned(), "list".to_owned()]));
}

#[test]
fn diagnostics_error_envelope_maps_cli_and_system_errors() {
    let diag = DiagnosticsCommand::new();

    let unknown = CliError::UnknownCommand("bogus".to_owned());
    let env = diag.error_envelope(&unknown);
    assert!(!env.ok);
    assert_eq!(env.error.code, CliErrorCode::UnknownCommand.as_str());
    assert_eq!(env.error.message, "bogus");
    assert_eq!(env.error.stage, None);
    assert_eq!(unknown.exit_code(), 2);

    let ctrl = CliError::System(SystemDomainError::Controller(SystemControllerError::new(
        SystemErrorCode::ActiveJobConflict,
        MessageVO::new("already running"),
        PipelineStage::Compositing,
    )));
    let sys_env = diag.error_envelope(&ctrl);
    assert_eq!(sys_env.error.code, "ACTIVE_JOB_CONFLICT");
    assert_eq!(sys_env.error.message, "already running");
    assert_eq!(sys_env.error.stage.as_deref(), Some("compositing"));
    assert_eq!(ctrl.exit_code(), 1);
}

#[test]
fn banner_collapses_below_40_cols_and_caps_at_60() {
    let narrow = render_banner(30);
    assert_eq!(narrow, "== PSD Timelapse Interactive ==");

    let wide = render_banner(120);
    let lines: Vec<&str> = wide.lines().collect();
    assert_eq!(lines.len(), 3);
    assert_eq!(lines[0].len(), 60);
    assert_eq!(lines[2].len(), 60);
    assert!(lines[1].contains("PSD Timelapse Interactive"));
}

#[test]
fn path_matches_prioritizes_directories_and_psd_files() {
    let tmp = tempfile::tempdir().expect("tempdir");
    let root = tmp.path();
    fs::create_dir(root.join("subdir")).expect("mkdir");
    fs::write(root.join("alpha.psd"), b"psd").expect("write psd");
    fs::write(root.join("notes.txt"), b"txt").expect("write txt");

    let bare_prefix = format!("{}/", root.display());
    let bare_matches = path_matches(&bare_prefix);
    assert!(bare_matches.iter().any(|m| m.ends_with("subdir/")));
    assert!(bare_matches.iter().any(|m| m.ends_with("alpha.psd")));
    assert!(!bare_matches.iter().any(|m| m.ends_with("notes.txt")));

    let typed_prefix = format!("{}/no", root.display());
    let typed_matches = path_matches(&typed_prefix);
    assert_eq!(
        typed_matches,
        vec![
            PathBuf::from(root)
                .join("notes.txt")
                .to_string_lossy()
                .into_owned()
        ]
    );
}

#[test]
fn remediation_hints_and_ratatui_progress_render() {
    assert!(remediation_hint("missing-file").is_some());
    assert!(remediation_hint("usage-error").is_some());
    assert!(remediation_hint("ACTIVE_JOB_CONFLICT").is_some());
    assert!(remediation_hint("unknown-token").is_none());

    let line = render_progress_frame("compositing", 42.5, "frame 12/30", 80);
    assert!(line.contains("compositing"));
    assert!(line.contains("42.5%"));
    assert!(line.contains("frame 12/30"));
}
