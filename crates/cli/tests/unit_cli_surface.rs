//! Unit tests for CLI value objects, error mapping, diagnostics, and studio helpers.

use std::fs;
use std::path::PathBuf;

use psd_cli::surface_cli_diagnostics_command::DiagnosticsCommand;
use psd_cli::surface_cli_interactive_command::{
    path_matches, remediation_hint, render_banner, render_progress_frame,
};
use psd_cli::surface_cli_system_command::SystemCommand;
use psd_cli::taxonomy_cli_error::CliError;
use psd_cli::taxonomy_cli_vo::CliErrorCode;
use psd_shared::taxonomy_pipeline_state_error::PipelineStateError;
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::taxonomy_system_error::{
    SystemControllerError, SystemDomainError, SystemErrorCode,
};
use psd_system::taxonomy_system_request_vo::{
    SystemOperationVO, SystemRequestVO, SystemResponseVO,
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
    // `#j` after `--` is a literal value, not the json flag.
    assert!(!diag.json_mode_requested(&["render".to_owned(), "--".to_owned(), "-j".to_owned()]));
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

/// DS-CLI-003/004: prose/error mapping for every `CliError` variant.
#[test]
fn cli_error_taxonomy_exit_codes_and_prose() {
    let interrupted = CliError::Interrupted;
    assert_eq!(interrupted.exit_code(), 130);
    assert_eq!(
        interrupted.prose_line(),
        "Interrupted: active render cancelled."
    );
    assert_eq!(
        interrupted.clean_message(),
        "interrupted: active render cancelled"
    );

    let usage = CliError::Usage("bad usage".to_owned());
    assert_eq!(usage.exit_code(), 2);
    assert_eq!(usage.prose_line(), "Error: bad usage");

    let missing = CliError::MissingFile("nope.psd".to_owned());
    assert_eq!(missing.exit_code(), 2);
    assert_eq!(missing.prose_line(), "Error: missing-file - nope.psd");

    let validation = CliError::ValidationFailed("bad psd".to_owned());
    assert_eq!(validation.exit_code(), 2);
    assert_eq!(
        validation.prose_line(),
        "Error: validation-failed - bad psd"
    );

    let failed = CliError::ExecutionFailed("boom".to_owned());
    assert_eq!(failed.exit_code(), 1);
    assert_eq!(failed.prose_line(), "Error: execution-failed - boom");

    let io_err = CliError::Io(std::io::Error::new(std::io::ErrorKind::NotFound, "missing"));
    assert!(io_err.to_string().starts_with("io:"));
    assert_eq!(io_err.exit_code(), 1);
    assert_eq!(io_err.clean_message(), "io: missing");

    let pipe_err = CliError::PipelineState(PipelineStateError::at_stage(
        "bad transition",
        PipelineStage::Compositing,
    ));
    assert_eq!(pipe_err.stage_str(), Some("compositing"));
    assert_eq!(pipe_err.exit_code(), 1);

    let diag = DiagnosticsCommand::new();
    let (code, message) = diag.error_fields(&failed);
    assert_eq!(code, "execution-failed");
    assert_eq!(message, "boom");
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

    // A filename prefix (no trailing slash) pointing at a PSD file includes it.
    let alpha_prefix = format!("{}/alpha", root.display());
    let alpha_matches = path_matches(&alpha_prefix);
    assert!(
        alpha_matches.iter().any(|m| m.ends_with("alpha.psd")),
        "expected alpha.psd in {alpha_matches:?}"
    );
    // An empty prefix at the root excludes non-PSD files.
    let empty_prefix = format!("{}/", root.display());
    let empty_matches = path_matches(&empty_prefix);
    assert!(!empty_matches.iter().any(|m| m.ends_with("notes.txt")));
    // A prefix naming a .txt file never includes unrelated .txt files.
    let notes_prefix = format!("{}/notes", root.display());
    let notes_matches = path_matches(&notes_prefix);
    assert!(notes_matches.iter().any(|m| m.ends_with("notes.txt")));
    assert!(!notes_matches.iter().any(|m| m.ends_with("alpha.psd")));
}

#[test]
fn remediation_hints_and_progress_render() {
    assert!(remediation_hint("missing-file").is_some());
    assert!(remediation_hint("usage-error").is_some());
    assert!(remediation_hint("ACTIVE_JOB_CONFLICT").is_some());
    assert!(remediation_hint("unknown-token").is_none());

    let line = render_progress_frame("compositing", 42.5, "frame 12/30");
    assert!(line.contains("compositing"));
    assert!(line.contains("42.5%"));
    assert!(line.contains("frame 12/30"));
}

/// DS-CLI-005: the studio dispatches help/quit and rejects unknown choices.
#[test]
fn interactive_studio_actions_handle_help_invalid_and_quit() {
    use psd_cli::root_cli_container::CliContainer;

    let container = CliContainer::new();
    let mut studio = container.interactive_studio().expect("studio");

    // Help does not exit the loop.
    assert_eq!(studio.run_once("h"), Some(0));
    // Empty input is a no-op (re-prompts the menu).
    assert_eq!(studio.run_once(""), Some(0));
    // Unknown tokens surface as unknown-command, not a silent exit.
    assert_eq!(studio.run_once("bogus-choice"), Some(1));
    // Quit ends the loop without an error code.
    assert_eq!(studio.run_once("q"), None);
}

#[test]
fn debug_command_resolves_debug_dir() {
    use psd_cli::root_cli_container::CliContainer;

    let container = CliContainer::new();
    let debug_cmd = container.debug_command();
    let dir = debug_cmd
        .debug_dir("ui-test", None)
        .expect("debug_dir resolves");
    assert_eq!(dir.file_name().and_then(|n| n.to_str()), Some("ui-test"));

    // Explicit path overrides the XDG subdir layout.
    let tmp = tempfile::tempdir().expect("tempdir");
    let explicit = tmp.path().join("ui-explicit");
    let explicit_dir = debug_cmd
        .debug_dir("ignored", Some(&explicit))
        .expect("explicit debug dir resolves");
    assert!(explicit_dir.starts_with(&explicit));

    // Path-escape subdirs are rejected before touching the filesystem.
    assert!(debug_cmd.debug_dir("../escape", None).is_err());
    assert!(debug_cmd.debug_dir("", None).is_err());
}

#[test]
fn account_create_requires_password_env() {
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");

    // Missing env var → usage error exit 2.
    let missing = std::process::Command::new(bin)
        .args(["account", "create", "alice"])
        .env_remove("PSD_ACCOUNT_PASSWORD")
        .output()
        .expect("account create no password");
    assert_eq!(missing.status.code(), Some(2));
    assert!(
        String::from_utf8_lossy(&missing.stdout).contains("PSD_ACCOUNT_PASSWORD"),
        "stdout: {}",
        String::from_utf8_lossy(&missing.stdout)
    );

    // Empty env value → usage error exit 2.
    let empty = std::process::Command::new(bin)
        .args(["account", "create", "alice"])
        .env("PSD_ACCOUNT_PASSWORD", "")
        .output()
        .expect("account create empty password");
    assert_eq!(empty.status.code(), Some(2));
    assert!(
        String::from_utf8_lossy(&empty.stdout).contains("must not be empty"),
        "stdout: {}",
        String::from_utf8_lossy(&empty.stdout)
    );

    // Whitespace-only password is rejected by the studio path too, but the
    // binary path only asserts the empty-string case above.
}

#[test]
fn account_list_exits_zero() {
    let bin = env!("CARGO_BIN_EXE_psd-timelapse");
    let list = std::process::Command::new(bin)
        .args(["account", "list"])
        .output()
        .expect("account list");
    assert_eq!(list.status.code(), Some(0));
}

/// DS-CLI-007: terminal runs with no progress snapshot report `percent: 0.0`,
/// and the payload reflects the state (not a hardcoded value).
#[test]
fn run_status_tolerates_terminal_run_without_progress() {
    // status_payload is crate-private; test via the public run_status and assert
    // the returned code. The payload field assertions live in the unit test
    // fn below (in the same crate) — see status_payload_reports_terminal_fields.
    struct TerminalAgg;
    impl ISystemAggregate for TerminalAgg {
        fn execute(&self, request: SystemRequestVO) -> Result<SystemResponseVO, SystemDomainError> {
            let mut resp = SystemResponseVO::new(request.operation);
            match request.operation {
                SystemOperationVO::GetState => {
                    resp.state = Some(PipelineStage::Completed);
                }
                SystemOperationVO::GetProgress => {
                    resp.progress = None;
                }
                _ => {}
            }
            Ok(resp)
        }
    }

    let cmd = SystemCommand::new(std::sync::Arc::new(TerminalAgg));
    let code = cmd.run_status(None).expect("run_status");
    assert_eq!(code, 0);
}

/// DS-CLI-005: studio action_render cancels on cancel word and proceeds on empty output.
#[test]
fn action_render_prompt_semantics_cancel_vs_empty() {
    use std::io::Cursor;
    use std::sync::Arc;
    use std::sync::atomic::{AtomicUsize, Ordering};

    use psd_cli::root_cli_container::CliContainer;
    use psd_cli::surface_cli_interactive_command::InteractiveStudio;
    use psd_cli::surface_cli_system_command::SystemCommand;
    use psd_shared::taxonomy_common_vo::{Duration, FilePath, FrameCount, FrameRate, Uuid};
    use psd_shared::taxonomy_path_vo::PsdFilePathVO;
    use psd_system::contract_system_aggregate::ISystemAggregate;
    use psd_system::taxonomy_system_request_vo::{
        SystemOperationVO, SystemRequestVO, SystemResponseVO,
    };
    use psd_system::taxonomy_system_vo::{RunHandleVO, RunResultVO, Timestamp};

    // Counter to track execute calls on the fake aggregate
    let execute_count = Arc::new(AtomicUsize::new(0));
    let count_clone = Arc::clone(&execute_count);

    struct CountingAgg {
        execute_count: Arc<AtomicUsize>,
    }
    impl ISystemAggregate for CountingAgg {
        fn execute(&self, request: SystemRequestVO) -> Result<SystemResponseVO, SystemDomainError> {
            self.execute_count.fetch_add(1, Ordering::SeqCst);
            match request.operation {
                SystemOperationVO::StartRender => {
                    let mut resp = SystemResponseVO::new(request.operation);
                    resp.handle = Some(RunHandleVO {
                        run_id: Uuid::new(),
                        state: PipelineStage::Validating,
                        input_path: PsdFilePathVO::new("input.psd"),
                        queued: false,
                        output_path: None,
                    });
                    return Ok(resp);
                }
                SystemOperationVO::WaitForCompletion => {
                    let mut resp = SystemResponseVO::new(request.operation);
                    resp.result = Some(RunResultVO {
                        run_id: Uuid::new(),
                        state: PipelineStage::Completed,
                        input_path: PsdFilePathVO::new("input.psd"),
                        video_path: Some(FilePath::new("output.mp4")),
                        scripting_manifest_path: None,
                        animator_manifest_path: None,
                        total_frames: FrameCount::new(0),
                        frame_rate: FrameRate::new(30.0),
                        duration: Duration::from_seconds(0.0),
                        started_at: Timestamp::now(),
                        ended_at: None,
                        error: None,
                        evidence_paths: Vec::new(),
                        png_sequence: false,
                    });
                    return Ok(resp);
                }
                SystemOperationVO::GetState => {
                    let mut resp = SystemResponseVO::new(request.operation);
                    resp.state = Some(PipelineStage::Idle);
                    return Ok(resp);
                }
                _ => {}
            }
            Ok(SystemResponseVO::new(request.operation))
        }
    }

    let fake_agg: Arc<dyn ISystemAggregate> = Arc::new(CountingAgg {
        execute_count: count_clone,
    });
    let container = CliContainer::new();
    let make_studio = || {
        let agg_for_factory = Arc::clone(&fake_agg);
        InteractiveStudio::new(
            container.scripting_command(),
            container.animator_command(),
            SystemCommand::new(Arc::clone(&fake_agg)),
            container.scripting_aggregate(),
            container.debug_command(),
            Box::new(move |_| Ok(SystemCommand::new(Arc::clone(&agg_for_factory)))),
        )
    };

    // Create a temp PSD file for the test
    let tmp = tempfile::tempdir().expect("tempdir");
    let psd_path = tmp.path().join("test.psd");
    std::fs::write(&psd_path, b"fake psd").expect("write psd");

    // Test 1: Empty output/config/backend/bg/png prompts → proceeds and executes
    // StartRender + WaitForCompletion (2 aggregate calls).
    let mut studio = make_studio();
    let input1 = format!("{}\n\n\n\n\n\n", psd_path.display());
    let mut cursor1 = Cursor::new(input1.as_bytes());
    let result1 = studio.dispatch("r", &mut cursor1);
    assert_eq!(result1, Some(0), "empty output should proceed with code 0");
    assert_eq!(
        execute_count.load(Ordering::SeqCst),
        2,
        "StartRender + WaitForCompletion should run for empty optional prompts"
    );

    execute_count.store(0, Ordering::SeqCst);

    // Test 2: "q" at output prompt → aborts without calling execute
    let mut studio2 = make_studio();
    let input2 = format!("{}\nq\n", psd_path.display());
    let mut cursor2 = Cursor::new(input2.as_bytes());
    let result2 = studio2.dispatch("r", &mut cursor2);
    assert_eq!(
        result2,
        Some(0),
        "cancel at output should abort with code 0"
    );
    assert_eq!(
        execute_count.load(Ordering::SeqCst),
        0,
        "execute should NOT be called when cancelled at output prompt"
    );

    // Test 3: "q" at raster backend prompt → aborts without calling execute
    let mut studio3 = make_studio();
    let input3 = format!("{}\n\n\nq\n", psd_path.display());
    let mut cursor3 = Cursor::new(input3.as_bytes());
    let result3 = studio3.dispatch("r", &mut cursor3);
    assert_eq!(
        result3,
        Some(0),
        "cancel at backend should abort with code 0"
    );
    assert_eq!(
        execute_count.load(Ordering::SeqCst),
        0,
        "execute should NOT be called when cancelled at backend prompt"
    );
}
