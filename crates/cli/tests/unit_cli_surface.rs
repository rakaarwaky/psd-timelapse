use psd_cli::{
    CliError,
    surface_debug_command::{parse_compositor_args, run_debug},
    surface_help_command::run_help,
    surface_init_command::run_init,
    surface_job_command::run_job,
};
use psd_shared::taxonomy_common_vo::ErrorMessage;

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
    assert_eq!(run_job(&args(&["status"])), 1);
    assert_eq!(run_job(&args(&["cancel"])), 1);
}

#[test]
fn job_invalid_uuid_returns_one() {
    assert_eq!(run_job(&args(&["status", "not-a-uuid"])), 1);
    assert_eq!(run_job(&args(&["cancel", "not-a-uuid"])), 1);
}

#[test]
fn job_help_flags_return_zero_in_process() {
    for verb in ["run", "list", "status", "cancel"] {
        assert_eq!(run_job(&args(&[verb, "--help"])), 0, "verb={verb} --help");
        assert_eq!(run_job(&args(&[verb, "-h"])), 0, "verb={verb} -h");
    }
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
            .contains("expected run|list|status|cancel")
    );
    assert!(
        CliError::MissingInputPath
            .to_string()
            .contains("job run <input.psd>")
    );
    assert!(
        CliError::MissingJobId
            .to_string()
            .contains("job status <id>")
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
