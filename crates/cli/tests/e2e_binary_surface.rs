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
    assert!(
        stderr.contains(env!("CARGO_PKG_VERSION")),
        "stderr: {stderr}"
    );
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
fn job_render_help_shows_usage() {
    let output = run(&["job", "render", "--help"]);
    assert!(output.status.success());
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(stderr.contains("job render <job_id> [--format mp4|png]"));
    assert!(stderr.contains("png"));
    assert!(stderr.contains("mp4"));
}

#[test]
fn job_bare_help_and_dash_h_return_zero_with_subcommand_summary() {
    for args in [
        &["job", "--help"][..],
        &["job", "-h"][..],
        &["job", "help"][..],
    ] {
        let output = run(args);
        assert!(output.status.success(), "args: {args:?}");
        let stderr = String::from_utf8_lossy(&output.stderr);
        assert!(
            stderr.contains("job <run|render|list|status|cancel>"),
            "help summary must list subcommands: {stderr}"
        );
        assert!(
            stderr.contains("[--format mp4|png]"),
            "help summary must advertise --format: {stderr}"
        );
    }
}

#[test]
fn job_render_missing_id_and_invalid_uuid_exit_1() {
    let missing = run(&["job", "render"]);
    assert!(!missing.status.success());
    assert!(String::from_utf8_lossy(&missing.stderr).contains("missing job id"));

    let invalid = run(&["job", "render", "not-a-uuid"]);
    assert!(!invalid.status.success());
    assert!(String::from_utf8_lossy(&invalid.stderr).contains("invalid job id"));
}

#[test]
fn job_render_invalid_flag_and_missing_format_exit_1() {
    let valid_uuid = "00000000-0000-0000-0000-000000000000";

    let missing_val = run(&["job", "render", valid_uuid, "--format"]);
    assert!(!missing_val.status.success());
    assert!(String::from_utf8_lossy(&missing_val.stderr).contains("missing value for --format"));

    let flag_like_value = run(&["job", "render", valid_uuid, "--format", "-x"]);
    assert!(!flag_like_value.status.success());
    assert!(
        String::from_utf8_lossy(&flag_like_value.stderr).contains("missing value for --format")
    );

    let equals_empty = run(&["job", "render", valid_uuid, "--format="]);
    assert!(!equals_empty.status.success());
    assert!(String::from_utf8_lossy(&equals_empty.stderr).contains("missing value for --format"));

    let duplicate = run(&[
        "job",
        "render",
        valid_uuid,
        "--format",
        "mp4",
        "--format",
        "png-sequence",
    ]);
    assert!(!duplicate.status.success());
    assert!(String::from_utf8_lossy(&duplicate.stderr).contains("duplicate --format"));

    let bad_flag = run(&["job", "render", valid_uuid, "--unknown"]);
    assert!(!bad_flag.status.success());
    assert!(String::from_utf8_lossy(&bad_flag.stderr).contains("unknown flag"));
}

#[test]
fn job_render_with_format_dispatches_to_job_aggregate() {
    let valid_uuid = "00000000-0000-0000-0000-000000000000";

    // Both formats and the omitted-format path dispatch to the job
    // aggregate (failing with `not found` against the empty registry).
    for args in [
        vec![
            "job".to_string(),
            "render".to_string(),
            valid_uuid.to_string(),
            "--format".to_string(),
            "mp4".to_string(),
        ],
        vec![
            "job".to_string(),
            "render".to_string(),
            valid_uuid.to_string(),
            "--format".to_string(),
            "png-sequence".to_string(),
        ],
        vec![
            "job".to_string(),
            "render".to_string(),
            valid_uuid.to_string(),
            "--format=png-sequence".to_string(),
        ],
        vec![
            "job".to_string(),
            "render".to_string(),
            "--format".to_string(),
            "png-sequence".to_string(),
            valid_uuid.to_string(),
        ],
        vec![
            "job".to_string(),
            "render".to_string(),
            valid_uuid.to_string(),
        ],
    ] {
        let output = Command::new(env!("CARGO_BIN_EXE_psd-timelapse"))
            .args(&args)
            .output()
            .expect("run CLI");
        let stderr = String::from_utf8_lossy(&output.stderr);
        assert!(
            output.status.success()
                || (stderr.contains("job error:") && stderr.contains("not found")),
            "args: {args:?}, stderr: {stderr}"
        );
    }
}

fn run_with_env(args: &[&str], env_transport: Option<&str>) -> std::process::Output {
    let mut cmd = Command::new(env!("CARGO_BIN_EXE_psd-timelapse"));
    cmd.args(args);
    match env_transport {
        Some(val) => {
            cmd.env("EFFECTCRAFT_TRANSPORT", val);
        }
        None => {
            cmd.env_remove("EFFECTCRAFT_TRANSPORT");
        }
    }
    cmd.output().expect("run CLI")
}

fn temp_fixture_copy(tag: &str) -> (std::path::PathBuf, std::path::PathBuf) {
    let dir = std::env::temp_dir().join(format!("psd-cli-e2e-{}-{tag}", std::process::id()));
    let _ = std::fs::remove_dir_all(&dir);
    std::fs::create_dir_all(&dir).expect("create temp dir");
    let src = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .join("fixtures")
        .join("fixture-simple.psd");
    let dst = dir.join("fixture-simple.psd");
    std::fs::copy(&src, &dst).expect("copy fixture");
    (dir, dst)
}

#[test]
fn job_status_help_via_dash_h_shows_usage() {
    let output = run(&["job", "status", "-h"]);
    assert!(output.status.success());
    assert!(String::from_utf8_lossy(&output.stderr).contains("job status <job_id>"));
}

#[test]
fn help_advertises_debug_compositor_effectcraft_transport() {
    let output = run(&["--help"]);
    assert!(output.status.success());
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        stderr.contains(
            "debug compositor <input.psd> [--effectcraft-transport <subprocess|mcp-stdio|bridge-tcp|fake>]"
        ),
        "help must advertise --effectcraft-transport: {stderr}"
    );
    assert!(
        stderr.contains("job <run|render|list|status|cancel>"),
        "top-level help must advertise the job subcommands: {stderr}"
    );
    assert!(
        stderr.contains("--format mp4|png"),
        "top-level help must mention the render formats: {stderr}"
    );
}

#[test]
fn debug_compositor_missing_transport_value_exits_1() {
    for args in [
        &["debug", "compositor", "foo.psd", "--effectcraft-transport"][..],
        &["debug", "compositor", "foo.psd", "--effectcraft-transport="][..],
    ] {
        let output = run(args);
        assert!(!output.status.success());
        let stderr = String::from_utf8_lossy(&output.stderr);
        assert!(
            stderr.contains("missing value")
                && stderr.contains("subprocess|mcp-stdio|bridge-tcp|fake"),
            "missing value error must mention valid options: {stderr}"
        );
    }
}

#[test]
fn debug_compositor_invalid_transport_fails_before_scripting() {
    let (dir, psd) = temp_fixture_copy("invalid-before-scripting");
    let psd_str = psd.to_string_lossy().into_owned();
    let output = run_with_env(
        &[
            "debug",
            "compositor",
            &psd_str,
            "--effectcraft-transport",
            "bogus",
        ],
        None,
    );
    assert!(!output.status.success());
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        stderr.contains("unrecognized --effectcraft-transport value \"bogus\"")
            && stderr.contains("subprocess|mcp-stdio|bridge-tcp|fake"),
        "invalid value error must mention valid options: {stderr}"
    );
    assert!(
        !psd.with_extension("manifest.json").exists(),
        "invalid --effectcraft-transport must fail before scripting writes manifest.json"
    );
    assert!(
        !dir.join(".psd-timelapse-debug").exists(),
        "invalid --effectcraft-transport must fail before animator creates .psd-timelapse-debug"
    );
    let _ = std::fs::remove_dir_all(&dir);
}

#[test]
fn debug_compositor_fake_cli_flag_and_equals_syntax_succeed_without_env() {
    for (tag, flag_before) in [("space-after", false), ("eq-before", true)] {
        let (dir, psd) = temp_fixture_copy(tag);
        let psd_str = psd.to_string_lossy().into_owned();
        let output = if flag_before {
            run_with_env(
                &[
                    "debug",
                    "compositor",
                    "--effectcraft-transport=fake",
                    &psd_str,
                ],
                None,
            )
        } else {
            run_with_env(
                &[
                    "debug",
                    "compositor",
                    &psd_str,
                    "--effectcraft-transport",
                    "fake",
                ],
                None,
            )
        };
        let stderr = String::from_utf8_lossy(&output.stderr);
        let stdout = String::from_utf8_lossy(&output.stdout);
        assert!(
            output.status.success(),
            "debug compositor with fake transport ({tag}) must succeed: {stderr}"
        );
        assert!(
            !stdout.contains("camera_keyframes"),
            "debug compositor must not dump camera-manifest.json to stdout"
        );
        assert_eq!(
            stdout.trim(),
            dir.join(".psd-timelapse-debug")
                .join("psd-timelapse.ecproj")
                .to_string_lossy(),
            "debug compositor stdout must only emit the .ecproj path, got: {stdout}"
        );
        assert!(
            dir.join(".psd-timelapse-debug")
                .join("psd-timelapse.ecproj")
                .is_file(),
            "fake transport must write .ecproj"
        );
        let _ = std::fs::remove_dir_all(&dir);
    }
}

#[test]
fn debug_compositor_cli_overrides_env_precedence() {
    // 1. Env=fake with no CLI flag -> uses Fake and succeeds.
    {
        let (dir, psd) = temp_fixture_copy("env-fake");
        let psd_str = psd.to_string_lossy().into_owned();
        let output = run_with_env(&["debug", "compositor", &psd_str], Some("fake"));
        assert!(
            output.status.success(),
            "EFFECTCRAFT_TRANSPORT=fake with no CLI flag must succeed: {}",
            String::from_utf8_lossy(&output.stderr)
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    // 2. Env=subprocess with CLI=fake -> CLI wins, uses Fake and succeeds.
    {
        let (dir, psd) = temp_fixture_copy("cli-fake-over-env-sub");
        let psd_str = psd.to_string_lossy().into_owned();
        let output = run_with_env(
            &[
                "debug",
                "compositor",
                &psd_str,
                "--effectcraft-transport",
                "fake",
            ],
            Some("subprocess"),
        );
        assert!(
            output.status.success(),
            "CLI fake must override EFFECTCRAFT_TRANSPORT=subprocess: {}",
            String::from_utf8_lossy(&output.stderr)
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    // 3. Env=fake with CLI=mcp-stdio -> CLI wins, does NOT use Fake.
    //    (When effectcraft-cli is absent on PATH, McpStdio spawn fails; when present, it runs McpStdio.)
    {
        let (dir, psd) = temp_fixture_copy("cli-mcp-over-env-fake");
        let psd_str = psd.to_string_lossy().into_owned();
        let has_cli = std::env::var_os("PATH")
            .map(|p| std::env::split_paths(&p).any(|d| d.join("effectcraft-cli").is_file()))
            .unwrap_or(false);
        let output = run_with_env(
            &[
                "debug",
                "compositor",
                &psd_str,
                "--effectcraft-transport",
                "mcp-stdio",
            ],
            Some("fake"),
        );
        if has_cli {
            assert!(
                output.status.success(),
                "CLI mcp-stdio with effectcraft-cli on PATH must succeed: {}",
                String::from_utf8_lossy(&output.stderr)
            );
            assert!(
                !String::from_utf8_lossy(&output.stdout).contains("camera_keyframes"),
                "CLI mcp-stdio must not dump camera-manifest.json to stdout"
            );
        } else {
            assert!(
                !output.status.success(),
                "CLI mcp-stdio must override EFFECTCRAFT_TRANSPORT=fake and not silently use Fake"
            );
        }
        let _ = std::fs::remove_dir_all(&dir);
    }
}

#[test]
fn debug_animator_emits_camera_manifest_to_stdout() {
    let (dir, psd) = temp_fixture_copy("animator-stdout");
    let psd_str = psd.to_string_lossy().into_owned();
    let output = run_with_env(&["debug", "animator", &psd_str], None);
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        output.status.success(),
        "debug animator must succeed: {stderr}"
    );
    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(
        stdout.contains("camera_keyframes"),
        "debug animator stdout must carry camera-manifest.json, got: {stdout}"
    );
    assert!(
        dir.join(".psd-timelapse-debug")
            .join("camera-manifest.json")
            .is_file(),
        "debug animator must write camera-manifest.json into .psd-timelapse-debug"
    );
    let _ = std::fs::remove_dir_all(&dir);
}
