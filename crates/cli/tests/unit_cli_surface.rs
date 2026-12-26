use std::path::Path;

use psd_cli::{
    CliError,
    surface_debug_command::{parse_compositor_args, run_debug},
    surface_help_command::run_help,
    surface_init_command::run_init,
    surface_job_command::{parse_job_args, run_job},
};
use psd_job::taxonomy_job_vo::JobOperationVO;
use psd_shared::taxonomy_common_vo::ErrorMessage;

/// Path to a fixture PSD relative to the workspace root.
fn fixture_path(name: &str) -> String {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name)
        .to_string_lossy()
        .into_owned()
}

fn args(items: &[&str]) -> Vec<String> {
    items.iter().map(|s| (*s).to_string()).collect()
}

#[test]
fn help_returns_zero() {
    assert_eq!(run_help(), 0);
}

#[test]
fn init_rejects_extra_args() {
    assert_eq!(run_init(&args(&["unexpected"])), 1);
}

#[test]
fn job_missing_or_unknown_verb_returns_one() {
    assert_eq!(run_job(&[]), 1);
    assert_eq!(run_job(&args(&["unknown"])), 1);
}

#[test]
fn job_missing_arguments_return_one() {
    assert_eq!(run_job(&args(&["run"])), 1);
    assert_eq!(run_job(&args(&["render"])), 1);
    assert_eq!(run_job(&args(&["status"])), 1);
    assert_eq!(run_job(&args(&["cancel"])), 1);
}

#[test]
fn job_invalid_uuid_returns_one() {
    assert_eq!(run_job(&args(&["render", "not-a-uuid"])), 1);
    assert_eq!(run_job(&args(&["status", "not-a-uuid"])), 1);
    assert_eq!(run_job(&args(&["cancel", "not-a-uuid"])), 1);
}

#[test]
fn job_render_invalid_flags_return_one() {
    let valid_uuid = "00000000-0000-0000-0000-000000000000";
    assert_eq!(run_job(&args(&["render", valid_uuid, "--format"])), 1);
    assert_eq!(run_job(&args(&["render", valid_uuid, "--format="])), 1);
    assert_eq!(run_job(&args(&["render", valid_uuid, "--bogus"])), 1);
    assert_eq!(run_job(&args(&["render", valid_uuid, "extra-arg"])), 1);
}

#[test]
fn job_help_flags_return_zero_in_process() {
    for verb in ["run", "render", "list", "status", "cancel"] {
        assert_eq!(run_job(&args(&[verb, "--help"])), 0, "verb={verb} --help");
        assert_eq!(run_job(&args(&[verb, "-h"])), 0, "verb={verb} -h");
    }
}

#[test]
fn job_help_and_dash_h_return_zero_with_subcommand_summary() {
    for flag in ["--help", "-h", "help"] {
        assert_eq!(run_job(&args(&[flag])), 0, "flag={flag}");
    }
}

#[test]
fn job_run_rejects_corrupt_psd() {
    let path = fixture_path("corrupt.psd");
    assert_eq!(run_job(&args(&["run", path.as_str()])), 1);
}

#[test]
fn job_run_rejects_empty_psd() {
    let path = fixture_path("empty.psd");
    assert_eq!(run_job(&args(&["run", path.as_str()])), 1);
}

#[test]
fn job_run_accepts_valid_psd() {
    let path = fixture_path("fixture-simple.psd");
    assert_eq!(run_job(&args(&["run", path.as_str()])), 0);
}

#[test]
fn job_render_accepts_equals_and_flag_before_id() {
    let valid_uuid = "00000000-0000-0000-0000-000000000000";

    let request = parse_job_args(&["render", valid_uuid, "--format=png-sequence"])
        .expect("--format=png-sequence should parse");
    assert_eq!(request.render_format.as_deref(), Some("png-sequence"));

    let request =
        parse_job_args(&["render", valid_uuid, "--format=mp4"]).expect("--format=mp4 should parse");
    assert_eq!(request.render_format.as_deref(), Some("mp4"));

    let request = parse_job_args(&["render", "--format", "png-sequence", valid_uuid])
        .expect("flag-before-id should parse");
    assert_eq!(request.render_format.as_deref(), Some("png-sequence"));

    let request = parse_job_args(&["render", valid_uuid]).expect("no format should parse");
    assert!(request.render_format.is_none());
}

#[test]
fn job_render_duplicate_format_flag_rejected() {
    let valid_uuid = "00000000-0000-0000-0000-000000000000";
    assert_eq!(
        run_job(&args(&[
            "render",
            valid_uuid,
            "--format",
            "mp4",
            "--format",
            "png-sequence"
        ])),
        1
    );
    assert_eq!(
        run_job(&args(&[
            "render",
            valid_uuid,
            "--format=mp4",
            "--format=png-sequence"
        ])),
        1
    );
}

#[test]
fn job_render_rejects_flag_like_format_value() {
    let valid_uuid = "00000000-0000-0000-0000-000000000000";
    let result = parse_job_args(&["render", valid_uuid, "--format", "-x"]);
    assert!(
        matches!(result, Err(CliError::InvalidArgument(_))),
        "got: {result:?}"
    );
    let err = result.unwrap_err();
    assert!(err.to_string().contains("missing value for --format"));
}

#[test]
fn job_render_frame_parses_valid_frame() {
    let valid_uuid = "00000000-0000-0000-0000-000000000000";

    // `--frame N` (space form)
    let request = parse_job_args(&["render", valid_uuid, "--frame", "0"])
        .expect("--frame 0 should parse");
    assert_eq!(request.operation, JobOperationVO::Render);
    assert_eq!(request.frame, Some(0));
    assert!(request.render_format.is_none());

    // `--frame=N` (equals form)
    let request = parse_job_args(&["render", valid_uuid, "--frame=42"])
        .expect("--frame=42 should parse");
    assert_eq!(request.frame, Some(42));

    // `--frame` before the job id (flag-before-id, like --format)
    let request = parse_job_args(&["render", "--frame", "7", valid_uuid])
        .expect("flag-before-id should parse");
    assert_eq!(request.frame, Some(7));

    // `--format` + `--frame` together: both are captured; the frame wins at
    // render time (single-frame renders are PNG images).
    let request = parse_job_args(&["render", valid_uuid, "--format=mp4", "--frame", "5"])
        .expect("--format=mp4 --frame 5 should parse");
    assert_eq!(request.frame, Some(5));
    assert_eq!(request.render_format.as_deref(), Some("mp4"));

    // No --frame: frame stays None (full render).
    let request =
        parse_job_args(&["render", valid_uuid]).expect("no frame should parse");
    assert!(request.frame.is_none());
}

#[test]
fn job_render_frame_invalid_values_return_one() {
    let valid_uuid = "00000000-0000-0000-0000-000000000000";
    // non-numeric frame value
    assert_eq!(run_job(&args(&["render", valid_uuid, "--frame", "abc"])), 1);
    // negative frame value
    assert_eq!(run_job(&args(&["render", valid_uuid, "--frame", "-3"])), 1);
    // missing frame value
    assert_eq!(run_job(&args(&["render", valid_uuid, "--frame"])), 1);
    // empty `--frame=` value
    assert_eq!(run_job(&args(&["render", valid_uuid, "--frame="])), 1);
    // duplicate --frame flags
    assert_eq!(
        run_job(&args(&[
            "render",
            valid_uuid,
            "--frame",
            "1",
            "--frame",
            "2"
        ])),
        1
    );
}

#[test]
fn job_render_frame_error_messages_are_actionable() {
    let valid_uuid = "00000000-0000-0000-0000-000000000000";
    let err = parse_job_args(&["render", valid_uuid, "--frame", "abc"])
        .expect_err("--frame abc must fail");
    assert!(err.to_string().contains("invalid --frame value"));
    let err = parse_job_args(&["render", valid_uuid, "--frame", "1", "--frame", "2"])
        .expect_err("duplicate --frame must fail");
    assert!(err.to_string().contains("duplicate --frame"));
}

#[test]
fn debug_render_frame_usage_errors_return_one() {
    // Missing input path
    assert_eq!(run_debug(&args(&["render"])), 1);
    // Missing --frame entirely
    assert_eq!(run_debug(&args(&["render", "scene.psd"])), 1);
    // Missing --frame value
    assert_eq!(run_debug(&args(&["render", "scene.psd", "--frame"])), 1);
    // Non-numeric frame value
    assert_eq!(run_debug(&args(&["render", "scene.psd", "--frame", "abc"])), 1);
    // Empty --frame= value
    assert_eq!(run_debug(&args(&["render", "scene.psd", "--frame="])), 1);
    // Duplicate --frame
    assert_eq!(
        run_debug(&args(&[
            "render",
            "scene.psd",
            "--frame",
            "1",
            "--frame",
            "2"
        ])),
        1
    );
    // Unknown flag
    assert_eq!(run_debug(&args(&["render", "scene.psd", "--bogus"])), 1);
}

#[test]
fn debug_usage_errors_return_one() {
    assert_eq!(run_debug(&[]), 1);
    assert_eq!(run_debug(&args(&["unknown"])), 1);
    assert_eq!(run_debug(&args(&["scripting"])), 1);
    assert_eq!(run_debug(&args(&["animator"])), 1);
    assert_eq!(run_debug(&args(&["compositor"])), 1);
}

#[test]
fn parse_compositor_args_handles_valid_and_invalid_forms() {
    let (path, transport) = parse_compositor_args(&["scene.psd"]).expect("bare path");
    assert_eq!(path, "scene.psd");
    assert!(transport.is_none());

    let (path, transport) =
        parse_compositor_args(&["--effectcraft-transport=fake", "scene.psd"]).expect("eq before");
    assert_eq!(path, "scene.psd");
    assert!(transport.is_some());

    let (path, transport) =
        parse_compositor_args(&["scene.psd", "--effectcraft-transport", "fake"])
            .expect("space after");
    assert_eq!(path, "scene.psd");
    assert!(transport.is_some());

    assert!(parse_compositor_args(&[]).is_err());
    assert!(parse_compositor_args(&["scene.psd", "--effectcraft-transport"]).is_err());
    assert!(parse_compositor_args(&["scene.psd", "--effectcraft-transport="]).is_err());
    assert!(parse_compositor_args(&["scene.psd", "--effectcraft-transport", "bogus"]).is_err());
    assert!(parse_compositor_args(&["scene.psd", "--unknown-flag"]).is_err());
    assert!(parse_compositor_args(&["a.psd", "b.psd"]).is_err());
}

#[test]
fn cli_error_display_messages_are_stable() {
    assert!(
        CliError::MissingVerb
            .to_string()
            .contains("expected run|render|list|status|cancel")
    );
    assert!(
        CliError::MissingInputPath
            .to_string()
            .contains("job run <input.psd>")
    );
    assert!(
        CliError::MissingJobId
            .to_string()
            .contains("job render <id>")
    );
    assert!(
        CliError::InvalidJobId(ErrorMessage::new("abc"))
            .to_string()
            .contains("abc")
    );
    assert!(
        CliError::UnknownVerb(ErrorMessage::new("nope"))
            .to_string()
            .contains("nope")
    );
    assert_eq!(CliError::PrintUsage.to_string(), "usage requested");
}
