use std::process::Command;

#[cfg(unix)]
#[test]
fn debug_render_requests_gpu_from_effectcraft() {
    use std::os::unix::fs::PermissionsExt;

    let (dir, psd) = temp_fixture_copy("debug-render-gpu");
    let fake_cli = dir.join("effectcraft-cli");
    std::fs::write(
        &fake_cli,
        "#!/bin/sh\ngpu=0\nwhile [ $# -gt 0 ]; do\n  case \"$1\" in --gpu) gpu=1;; esac\n  shift\ndone\n[ \"$gpu\" = 1 ]\n",
    )
    .expect("write fake CLI");
    std::fs::set_permissions(&fake_cli, std::fs::Permissions::from_mode(0o755))
        .expect("make fake CLI executable");
    let output = Command::new(bin())
        .current_dir(&dir)
        .env("PATH", &dir)
        .env("EFFECTCRAFT_TRANSPORT", "fake")
        .args(["debug", "render"])
        .arg(&psd)
        .args(["--frame", "0"])
        .output()
        .expect("run debug render");
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    std::fs::remove_dir_all(dir).expect("remove fixture directory");
}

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
    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(stdout.contains("psd-timelapse"), "stdout: {stdout}");
    assert!(
        stdout.contains(env!("CARGO_PKG_VERSION")),
        "stdout: {stdout}"
    );
    assert!(output.stderr.is_empty(), "version must not print to stderr");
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
    assert!(String::from_utf8_lossy(&output.stderr).contains("PSD file not found"));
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
    assert!(stderr.contains("job render <job_id> [--format mp4|png-sequence]"));
    assert!(stderr.contains("psd-timelapse.ecproj"));
    assert!(stderr.contains("generated"));
    assert!(stderr.contains("job run"));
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
            stderr.contains("[--format mp4|png-sequence]"),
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
    // Hermetic: a fresh XDG data dir guarantees an empty ledger, so every
    // dispatch fails with the deterministic not-found error (BE-S5-002).
    let tmp = TempTestDir::new("render-dispatch");
    let xdg_data = tmp.path().join("xdg-data");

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
            .env("XDG_DATA_HOME", &xdg_data)
            .args(&args)
            .output()
            .expect("run CLI");
        let stderr = String::from_utf8_lossy(&output.stderr);
        assert!(
            !output.status.success()
                && stderr.contains("job error:")
                && stderr.contains("not found"),
            "args: {args:?}, stderr: {stderr}"
        );
    }
}

/// Runs the CLI with the child process's working directory set so the
/// `.debug` work directory (created at the process cwd by the CLI debug
/// surface) lands inside `cwd` instead of next to the test harness.
fn run_with_env_cwd(
    args: &[&str],
    env_transport: Option<&str>,
    cwd: &std::path::Path,
) -> std::process::Output {
    let mut cmd = Command::new(env!("CARGO_BIN_EXE_psd-timelapse"));
    cmd.args(args);
    cmd.current_dir(cwd);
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
        stderr.contains("debug compositor <input.psd> [--effectcraft-transport <mcp-stdio|fake>]",),
        "help must advertise --effectcraft-transport: {stderr}"
    );
    assert!(
        stderr.contains("job <run|render|list|status|cancel>"),
        "top-level help must advertise the job subcommands: {stderr}"
    );
    assert!(
        stderr.contains("--format mp4|png-sequence"),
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
            stderr.contains("missing value for --effectcraft-transport"),
            "missing value error must name the flag: {stderr}"
        );
    }
}

#[test]
fn debug_compositor_invalid_transport_fails_before_scripting() {
    let (dir, psd) = temp_fixture_copy("invalid-before-scripting");
    let psd_str = psd.to_string_lossy().into_owned();
    let output = run_with_env_cwd(
        &[
            "debug",
            "compositor",
            &psd_str,
            "--effectcraft-transport",
            "bogus",
        ],
        None,
        &dir,
    );
    assert!(!output.status.success());
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        stderr.contains("unrecognized --effectcraft-transport value \"bogus\"")
            && stderr.contains("mcp-stdio|fake"),
        "invalid value error must mention valid options: {stderr}"
    );
    assert!(
        !psd.with_extension("manifest.json").exists(),
        "invalid --effectcraft-transport must fail before scripting writes manifest.json"
    );
    assert!(
        !dir.join(".debug").join("fixture-simple").exists(),
        "invalid --effectcraft-transport must fail before animator creates .debug"
    );
    let _ = std::fs::remove_dir_all(&dir);
}

#[test]
fn debug_compositor_fake_cli_flag_and_equals_syntax_succeed_without_env() {
    for (tag, flag_before) in [("space-after", false), ("eq-before", true)] {
        let (dir, psd) = temp_fixture_copy(tag);
        let psd_str = psd.to_string_lossy().into_owned();
        let output = if flag_before {
            run_with_env_cwd(
                &[
                    "debug",
                    "compositor",
                    "--effectcraft-transport=fake",
                    &psd_str,
                ],
                None,
                &dir,
            )
        } else {
            run_with_env_cwd(
                &[
                    "debug",
                    "compositor",
                    &psd_str,
                    "--effectcraft-transport",
                    "fake",
                ],
                None,
                &dir,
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
            dir.join(".debug")
                .join("fixture-simple")
                .join("psd-timelapse.ecproj")
                .to_string_lossy(),
            "debug compositor stdout must only emit the .ecproj path (absolute), got: {stdout}"
        );
        assert!(
            dir.join(".debug")
                .join("fixture-simple")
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
        let output = run_with_env_cwd(&["debug", "compositor", &psd_str], Some("fake"), &dir);
        assert!(
            output.status.success(),
            "EFFECTCRAFT_TRANSPORT=fake with no CLI flag must succeed: {}",
            String::from_utf8_lossy(&output.stderr)
        );
        let _ = std::fs::remove_dir_all(&dir);
    }

    // 2. Env=mcp-stdio with CLI=fake -> CLI wins, uses Fake and succeeds.
    {
        let (dir, psd) = temp_fixture_copy("cli-fake-over-env-sub");
        let psd_str = psd.to_string_lossy().into_owned();
        let output = run_with_env_cwd(
            &[
                "debug",
                "compositor",
                &psd_str,
                "--effectcraft-transport",
                "fake",
            ],
            Some("mcp-stdio"),
            &dir,
        );
        assert!(
            output.status.success(),
            "CLI fake must override EFFECTCRAFT_TRANSPORT=mcp-stdio: {}",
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
        let output = run_with_env_cwd(
            &[
                "debug",
                "compositor",
                &psd_str,
                "--effectcraft-transport",
                "mcp-stdio",
            ],
            Some("fake"),
            &dir,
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
    let output = run_with_env_cwd(&["debug", "animator", &psd_str], None, &dir);
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        output.status.success(),
        "debug animator must succeed: {stderr}"
    );
    let stdout = String::from_utf8_lossy(&output.stdout);
    let camera_manifest = dir
        .join(".debug")
        .join("fixture-simple")
        .join("camera-manifest.json");
    assert_eq!(
        stdout.trim(),
        camera_manifest.to_string_lossy().as_ref(),
        "debug animator stdout must be the bare camera-manifest path (DS-CLI-005), got: {stdout}"
    );
    assert!(
        !stdout.contains("camera_keyframes"),
        "debug animator stdout must not dump camera-manifest.json, got: {stdout}"
    );
    assert!(
        !stdout.contains("brush_layers"),
        "debug animator stdout must not dump brush-manifest.json, got: {stdout}"
    );
    assert!(
        dir.join(".debug")
            .join("fixture-simple")
            .join("camera-manifest.json")
            .is_file(),
        "debug animator must write camera-manifest.json into .debug"
    );
    let _ = std::fs::remove_dir_all(&dir);
}

fn bin() -> &'static str {
    env!("CARGO_BIN_EXE_psd-timelapse")
}

struct TempTestDir(std::path::PathBuf);

impl TempTestDir {
    fn new(prefix: &str) -> Self {
        let dir = std::env::temp_dir().join(format!(
            "psd-cli-e2e-{prefix}-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .map_or(0, |d| d.as_nanos())
        ));
        std::fs::create_dir_all(&dir).expect("create temp test dir");
        Self(dir)
    }

    fn path(&self) -> &std::path::Path {
        &self.0
    }
}

impl Drop for TempTestDir {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

#[test]
fn debug_help_and_compositor_help_return_zero() {
    for args in [
        &["debug", "--help"][..],
        &["debug", "-h"][..],
        &["debug", "compositor", "--help"][..],
        &["debug", "compositor", "-h"][..],
    ] {
        let output = run(args);
        assert!(
            output.status.success(),
            "expected exit 0 for {args:?}, stderr: {}",
            String::from_utf8_lossy(&output.stderr)
        );
    }
}

#[test]
fn debug_compositor_supports_relative_unicode_space_filename() {
    let tmp = TempTestDir::new("unicode-space");
    let src =
        std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    let filename = "ユニークドキュメント の PSD-fixture-simple.psd";
    std::fs::copy(&src, tmp.path().join(filename)).expect("copy fixture");

    let output = Command::new(bin())
        .current_dir(tmp.path())
        .args([
            "debug",
            "compositor",
            filename,
            "--effectcraft-transport",
            "fake",
        ])
        .output()
        .expect("run debug compositor");
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        output.status.success(),
        "debug compositor with relative Unicode+space path must succeed: {stderr}"
    );
    let stdout = String::from_utf8_lossy(&output.stdout);
    let ecproj = std::path::Path::new(stdout.trim());
    assert_eq!(
        ecproj,
        tmp.path()
            .join(".debug")
            .join("ユニークドキュメント の PSD-fixture-simple")
            .join("psd-timelapse.ecproj")
    );
    assert!(
        ecproj.is_file(),
        "expected .ecproj file on disk: {}",
        ecproj.display()
    );
    assert!(
        tmp.path()
            .join("ユニークドキュメント の PSD-fixture-simple.manifest.json")
            .is_file(),
        "expected manifest.json next to input PSD"
    );

    // Nested relative path with space + Unicode: the process cwd is the tmp
    // root, so `.debug/<stem>` lands at the tmp root — not in "sub dir/".
    let sub_dir = tmp.path().join("sub dir");
    std::fs::create_dir_all(&sub_dir).expect("sub dir");
    let nested_rel = "sub dir/ユニーク.psd";
    std::fs::copy(&src, tmp.path().join(nested_rel)).expect("copy nested fixture");
    let nested_out = Command::new(bin())
        .current_dir(tmp.path())
        .args([
            "debug",
            "compositor",
            nested_rel,
            "--effectcraft-transport",
            "fake",
        ])
        .output()
        .expect("run nested debug compositor");
    assert!(
        nested_out.status.success(),
        "nested relative Unicode+space path must succeed: {}",
        String::from_utf8_lossy(&nested_out.stderr)
    );
    let nested_ecproj = std::path::Path::new(
        std::str::from_utf8(&nested_out.stdout)
            .expect("utf8 stdout")
            .trim(),
    );
    assert_eq!(
        nested_ecproj,
        tmp.path()
            .join(".debug")
            .join("ユニーク")
            .join("psd-timelapse.ecproj")
    );
}

#[cfg(unix)]
#[test]
fn job_status_reports_live_rendering_progress_during_encode() {
    use std::os::unix::fs::PermissionsExt;

    let tmp = TempTestDir::new("live-progress");
    let xdg_data = tmp.path().join("xdg-data");
    let fake_bin_dir = tmp.path().join("fake-bin");
    std::fs::create_dir_all(&xdg_data).expect("xdg dir");
    std::fs::create_dir_all(&fake_bin_dir).expect("bin dir");

    let psd_path = tmp.path().join("sample.psd");
    let fixture_src =
        std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    std::fs::copy(&fixture_src, &psd_path).expect("copy fixture");

    let run_out = Command::new(bin())
        .env("XDG_DATA_HOME", &xdg_data)
        .env("EFFECTCRAFT_TRANSPORT", "fake")
        .args(["job", "run", &psd_path.to_string_lossy()])
        .output()
        .expect("run job");
    assert!(
        run_out.status.success(),
        "{}",
        String::from_utf8_lossy(&run_out.stderr)
    );
    let run_stdout = String::from_utf8_lossy(&run_out.stdout);
    let job_id = run_stdout
        .lines()
        .next()
        .and_then(|l| l.strip_prefix("job "))
        .and_then(|l| l.strip_suffix(" queued"))
        .expect("extract job id")
        .to_owned();
    let output_line = run_stdout
        .lines()
        .find(|l| l.trim_start().starts_with("output:"))
        .expect("output line");
    let out_mp4 = output_line
        .split_once("output:")
        .expect("split output")
        .1
        .trim();
    let work_dir = std::path::Path::new(out_mp4).parent().expect("work dir");
    let scene_dir = work_dir.join(&job_id);
    std::fs::create_dir_all(&scene_dir).expect("create per-job scene dir");
    std::fs::write(scene_dir.join("psd-timelapse.ecproj"), b"{}").expect("write ecproj");

    let gate_file = tmp.path().join("gate");
    let fake_cli = fake_bin_dir.join("effectcraft-cli");
    let script = format!(
        "#!/bin/sh\n\
         printf 'progress 50 100 1.0 1.0\\n' >&2\n\
         i=0\n\
         while [ ! -f \"{gate}\" ] && [ \"$i\" -lt 500 ]; do\n\
           sleep 0.02\n\
           i=$((i + 1))\n\
         done\n\
         printf 'mp4' > \"$5\"\n",
        gate = gate_file.display()
    );
    std::fs::write(&fake_cli, script).expect("write fake cli");
    let mut perms = std::fs::metadata(&fake_cli).expect("meta").permissions();
    perms.set_mode(0o755);
    std::fs::set_permissions(&fake_cli, perms).expect("chmod");

    let path_env = format!(
        "{}:{}",
        fake_bin_dir.display(),
        std::env::var("PATH").unwrap_or_default()
    );
    let mut render_child = Command::new(bin())
        .env("XDG_DATA_HOME", &xdg_data)
        .env("PATH", &path_env)
        .args(["job", "render", &job_id, "--format", "mp4"])
        .stdout(std::process::Stdio::null())
        .stderr(std::process::Stdio::piped())
        .spawn()
        .expect("spawn job render");

    let mut saw_rendering = false;
    for _ in 0..200 {
        if let Some(status) = render_child.try_wait().expect("try_wait") {
            panic!("job render exited early with {status}");
        }
        let status_out = Command::new(bin())
            .env("XDG_DATA_HOME", &xdg_data)
            .args(["job", "status", &job_id])
            .output()
            .expect("poll status");
        let status_stdout = String::from_utf8_lossy(&status_out.stdout);
        // Ledger writes are throttled to every 10% (BE-S4-001); during the
        // gated encode the persisted snapshot is the claim snapshot, so the
        // live signal is stage=rendering (not the in-flight 54% tick).
        if status_stdout.contains("stage=rendering") {
            saw_rendering = true;
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(25));
    }

    std::fs::write(&gate_file, b"go").expect("release gate");
    let render_output = render_child.wait_with_output().expect("wait render");
    let render_stderr = String::from_utf8_lossy(&render_output.stderr);
    assert!(
        render_output.status.success(),
        "job render should succeed, stderr: {render_stderr}"
    );
    assert!(
        render_stderr.contains("stage=rendering  progress=54%"),
        "foreground stderr should include live progress, got: {render_stderr}"
    );
    assert!(
        saw_rendering,
        "expected `job status` to report stage=rendering during encode"
    );
}

#[cfg(unix)]
fn assert_signal_terminates_and_reaps_child(sig: &str) {
    use std::os::unix::fs::PermissionsExt;

    let tmp = TempTestDir::new("signal-reap");
    let xdg_data = tmp.path().join("xdg-data");
    let fake_bin_dir = tmp.path().join("fake-bin");
    std::fs::create_dir_all(&xdg_data).expect("xdg dir");
    std::fs::create_dir_all(&fake_bin_dir).expect("bin dir");

    let psd_path = tmp.path().join("sample.psd");
    let fixture_src =
        std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    std::fs::copy(&fixture_src, &psd_path).expect("copy fixture");

    let run_out = Command::new(bin())
        .env("XDG_DATA_HOME", &xdg_data)
        .env("EFFECTCRAFT_TRANSPORT", "fake")
        .args(["job", "run", &psd_path.to_string_lossy()])
        .output()
        .expect("run job");
    assert!(
        run_out.status.success(),
        "{}",
        String::from_utf8_lossy(&run_out.stderr)
    );
    let run_stdout = String::from_utf8_lossy(&run_out.stdout);
    let job_id = run_stdout
        .lines()
        .next()
        .and_then(|l| l.strip_prefix("job "))
        .and_then(|l| l.strip_suffix(" queued"))
        .expect("extract job id")
        .to_owned();
    let output_line = run_stdout
        .lines()
        .find(|l| l.trim_start().starts_with("output:"))
        .expect("output line");
    let out_mp4 = output_line
        .split_once("output:")
        .expect("split output")
        .1
        .trim();
    let work_dir = std::path::Path::new(out_mp4).parent().expect("work dir");
    let scene_dir = work_dir.join(&job_id);
    std::fs::create_dir_all(&scene_dir).expect("create per-job scene dir");
    std::fs::write(scene_dir.join("psd-timelapse.ecproj"), b"{}").expect("write ecproj");

    let pid_file = tmp.path().join("child.pid");
    let fake_cli = fake_bin_dir.join("effectcraft-cli");
    let script = format!(
        "#!/bin/sh\n\
         printf '%s\\n' \"$$\" > \"{pid_file}.tmp\" && mv \"{pid_file}.tmp\" \"{pid_file}\"\n\
         exec sleep 30\n",
        pid_file = pid_file.display()
    );
    std::fs::write(&fake_cli, script).expect("write fake cli");
    let mut perms = std::fs::metadata(&fake_cli).expect("meta").permissions();
    perms.set_mode(0o755);
    std::fs::set_permissions(&fake_cli, perms).expect("chmod");

    let path_env = format!(
        "{}:{}",
        fake_bin_dir.display(),
        std::env::var("PATH").unwrap_or_default()
    );
    let render_child = Command::new(bin())
        .env("XDG_DATA_HOME", &xdg_data)
        .env("PATH", &path_env)
        .args(["job", "render", &job_id, "--format", "mp4"])
        .stdout(std::process::Stdio::null())
        .stderr(std::process::Stdio::piped())
        .spawn()
        .expect("spawn job render");

    let mut child_pid_str = None;
    for _ in 0..200 {
        if let Ok(raw) = std::fs::read_to_string(&pid_file)
            && raw.ends_with('\n')
            && !raw.trim().is_empty()
        {
            child_pid_str = Some(raw.trim().to_owned());
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(20));
    }
    let child_pid_str = child_pid_str.expect("child pid file should be written");
    let parent_pid = render_child.id().to_string();

    let kill_status = Command::new("kill")
        .args([sig, &parent_pid])
        .status()
        .expect("send signal");
    assert!(kill_status.success());

    let output = render_child.wait_with_output().expect("wait for parent");
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        !output.status.success(),
        "interrupted render ({sig}) must exit non-zero"
    );
    assert!(
        stderr.contains("interrupted by signal"),
        "expected 'interrupted by signal' on stderr for {sig}, got: {stderr}"
    );

    // Verify child process was terminated and reaped (not alive or zombie).
    let alive = Command::new("kill")
        .args(["-0", &child_pid_str])
        .stderr(std::process::Stdio::null())
        .status()
        .expect("check child pid");
    assert!(
        !alive.success(),
        "child effectcraft-cli pid {child_pid_str} must not remain alive after {sig}"
    );

    let status_out = Command::new(bin())
        .env("XDG_DATA_HOME", &xdg_data)
        .args(["job", "status", &job_id])
        .output()
        .expect("poll status after signal");
    let status_stdout = String::from_utf8_lossy(&status_out.stdout);
    assert!(
        status_stdout.contains("stage=failed"),
        "expected `job status` to report stage=failed after {sig}, got: {status_stdout}"
    );
}

#[cfg(unix)]
#[test]
fn job_render_sigint_terminates_and_reaps_child() {
    assert_signal_terminates_and_reaps_child("-INT");
}

#[cfg(unix)]
#[test]
fn job_render_sigterm_terminates_and_reaps_child() {
    assert_signal_terminates_and_reaps_child("-TERM");
}

#[cfg(unix)]
#[test]
fn job_render_sigkill_fallback_and_partial_output_cleanup_on_signal() {
    use std::os::unix::fs::PermissionsExt;

    let tmp = TempTestDir::new("sigkill-cleanup");
    let xdg_data = tmp.path().join("xdg-data");
    let fake_bin_dir = tmp.path().join("fake-bin");
    std::fs::create_dir_all(&xdg_data).expect("xdg dir");
    std::fs::create_dir_all(&fake_bin_dir).expect("bin dir");

    let psd_path = tmp.path().join("sample.psd");
    let fixture_src =
        std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    std::fs::copy(&fixture_src, &psd_path).expect("copy fixture");

    let run_out = Command::new(bin())
        .env("XDG_DATA_HOME", &xdg_data)
        .env("EFFECTCRAFT_TRANSPORT", "fake")
        .args(["job", "run", &psd_path.to_string_lossy()])
        .output()
        .expect("run job");
    assert!(
        run_out.status.success(),
        "{}",
        String::from_utf8_lossy(&run_out.stderr)
    );
    let run_stdout = String::from_utf8_lossy(&run_out.stdout);
    let job_id = run_stdout
        .lines()
        .next()
        .and_then(|l| l.strip_prefix("job "))
        .and_then(|l| l.strip_suffix(" queued"))
        .expect("extract job id")
        .to_owned();
    let output_line = run_stdout
        .lines()
        .find(|l| l.trim_start().starts_with("output:"))
        .expect("output line");
    let out_mp4 = output_line
        .split_once("output:")
        .expect("split output")
        .1
        .trim();
    let work_dir = std::path::Path::new(out_mp4).parent().expect("work dir");
    let scene_dir = work_dir.join(&job_id);
    std::fs::create_dir_all(&scene_dir).expect("create per-job scene dir");
    std::fs::write(scene_dir.join("psd-timelapse.ecproj"), b"{}").expect("write ecproj");

    let pid_file = tmp.path().join("child.pid");
    let fake_cli = fake_bin_dir.join("effectcraft-cli");
    // Ignore SIGTERM to force the parent's SIGKILL fallback, and write a partial
    // output file to `$5` before signaling readiness via pid_file.
    let script = format!(
        "#!/bin/sh\n\
         trap '' TERM\n\
         printf 'partial' > \"$5\"\n\
         printf '%s\\n' \"$$\" > \"{pid_file}.tmp\" && mv \"{pid_file}.tmp\" \"{pid_file}\"\n\
         i=0\n\
         while [ \"$i\" -lt 300 ]; do\n\
           sleep 0.1\n\
           i=$((i + 1))\n\
         done\n",
        pid_file = pid_file.display()
    );
    std::fs::write(&fake_cli, script).expect("write fake cli");
    let mut perms = std::fs::metadata(&fake_cli).expect("meta").permissions();
    perms.set_mode(0o755);
    std::fs::set_permissions(&fake_cli, perms).expect("chmod");

    let path_env = format!(
        "{}:{}",
        fake_bin_dir.display(),
        std::env::var("PATH").unwrap_or_default()
    );
    let render_child = Command::new(bin())
        .env("XDG_DATA_HOME", &xdg_data)
        .env("PATH", &path_env)
        .args(["job", "render", &job_id, "--format", "mp4"])
        .stdout(std::process::Stdio::null())
        .stderr(std::process::Stdio::piped())
        .spawn()
        .expect("spawn job render");

    let mut child_pid_str = None;
    for _ in 0..200 {
        if let Ok(raw) = std::fs::read_to_string(&pid_file)
            && raw.ends_with('\n')
            && !raw.trim().is_empty()
        {
            child_pid_str = Some(raw.trim().to_owned());
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(20));
    }
    let child_pid_str = child_pid_str.expect("child pid file should be written");
    let out_mp4_path = std::path::Path::new(out_mp4);
    assert!(
        out_mp4_path.exists(),
        "fake child should have created partial output before signal"
    );

    let parent_pid = render_child.id().to_string();
    let kill_status = Command::new("kill")
        .args(["-INT", &parent_pid])
        .status()
        .expect("send SIGINT");
    assert!(kill_status.success());

    let output = render_child.wait_with_output().expect("wait for parent");
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(!output.status.success());
    assert!(
        stderr.contains("interrupted by signal"),
        "expected 'interrupted by signal' on stderr, got: {stderr}"
    );

    let alive = Command::new("kill")
        .args(["-0", &child_pid_str])
        .stderr(std::process::Stdio::null())
        .status()
        .expect("check child pid");
    assert!(
        !alive.success(),
        "child pid {child_pid_str} must be reaped via SIGKILL fallback"
    );
    assert!(
        !out_mp4_path.exists(),
        "partial output {} must be removed on interrupt",
        out_mp4_path.display()
    );
}

// ─── SA-S1-001: every verb rejects extra positional/flag arguments ──────────

#[test]
fn job_verbs_reject_extra_arguments() {
    let tmp = TempTestDir::new("extra-args");
    let xdg_data = tmp.path().join("xdg-data");
    let valid_uuid = "00000000-0000-0000-0000-000000000000";
    let psd = tmp.path().join("input.psd");
    std::fs::write(&psd, b"not a psd").expect("write placeholder");
    let psd_str = psd.to_string_lossy().into_owned();
    for args in [
        vec!["job", "run", psd_str.as_str(), "extra.psd"],
        vec!["job", "list", "extra"],
        vec!["job", "status", valid_uuid, "junk"],
        vec!["job", "cancel", valid_uuid, "--force"],
    ] {
        let output = Command::new(bin())
            .env("XDG_DATA_HOME", &xdg_data)
            .args(&args)
            .output()
            .expect("run CLI");
        let stderr = String::from_utf8_lossy(&output.stderr);
        assert!(
            !output.status.success() && stderr.contains("usage error:"),
            "args: {args:?} must exit 1 with a usage error, stderr: {stderr}"
        );
        assert!(
            stderr.contains("unexpected argument"),
            "args: {args:?}, stderr: {stderr}"
        );
    }
}

#[test]
fn debug_scripting_and_animator_reject_extra_arguments() {
    let (dir, psd) = temp_fixture_copy("debug-extra-args");
    let psd_str = psd.to_string_lossy().into_owned();
    for args in [
        vec!["debug", "scripting", psd_str.as_str(), "--bogus"],
        vec!["debug", "scripting", psd_str.as_str(), "extra.psd"],
        vec!["debug", "animator", psd_str.as_str(), "extra.psd"],
    ] {
        let output = run_with_env_cwd(&args, Some("fake"), &dir);
        let stderr = String::from_utf8_lossy(&output.stderr);
        assert!(
            !output.status.success() && stderr.contains("usage error:"),
            "args: {args:?} must exit 1 with a usage error, stderr: {stderr}"
        );
        assert!(
            stderr.contains("unexpected argument"),
            "args: {args:?}, stderr: {stderr}"
        );
    }
    let _ = std::fs::remove_dir_all(&dir);
}

// ─── BE-S1-001 / D3: help and usage contract ────────────────────────────────

#[test]
fn debug_help_lists_all_four_stages_including_render() {
    let output = run(&["debug", "--help"]);
    assert!(output.status.success());
    let stderr = String::from_utf8_lossy(&output.stderr);
    for verb in ["scripting", "animator", "compositor", "render"] {
        assert!(
            stderr.contains(verb),
            "debug help must list {verb}: {stderr}"
        );
    }
    let missing = run(&["debug"]);
    let stderr = String::from_utf8_lossy(&missing.stderr);
    assert!(
        stderr.contains("scripting|animator|compositor|render"),
        "missing-verb error must list all four verbs: {stderr}"
    );
}

#[test]
fn init_help_prints_usage_and_exits_zero() {
    let output = run(&["init", "--help"]);
    assert!(output.status.success());
    assert!(String::from_utf8_lossy(&output.stderr).contains("init"));
}

#[test]
fn job_render_usage_includes_frame_flag() {
    let output = run(&["job", "render", "--help"]);
    assert!(output.status.success());
    assert!(
        String::from_utf8_lossy(&output.stderr).contains("[--frame N]"),
        "render usage must document --frame N"
    );
}

// ─── SA-S3-002: debug scripting prints the bare manifest path on stdout ─────

#[test]
fn debug_scripting_emits_bare_manifest_path_to_stdout() {
    let (dir, psd) = temp_fixture_copy("scripting-stdout");
    let psd_str = psd.to_string_lossy().into_owned();
    let output = run_with_env_cwd(&["debug", "scripting", &psd_str], Some("fake"), &dir);
    assert!(
        output.status.success(),
        "debug scripting must succeed: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    let stdout = String::from_utf8_lossy(&output.stdout);
    let manifest = psd.with_extension("manifest.json");
    assert_eq!(
        stdout.trim(),
        manifest.to_string_lossy().as_ref(),
        "debug scripting stdout must be the bare manifest path, got: {stdout}"
    );
    assert!(manifest.is_file(), "manifest must exist on disk");
    let _ = std::fs::remove_dir_all(&dir);
}

// ─── Job run execution (hermetic; moved from in-process unit tests) ─────────

#[test]
fn job_run_rejects_corrupt_psd() {
    let tmp = TempTestDir::new("run-corrupt");
    let fixture =
        std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/corrupt.psd");
    let output = Command::new(bin())
        .env("XDG_DATA_HOME", tmp.path().join("xdg-data"))
        .args(["job", "run", &fixture.to_string_lossy()])
        .output()
        .expect("run CLI");
    assert!(!output.status.success());
}

#[test]
fn job_run_rejects_empty_psd() {
    let tmp = TempTestDir::new("run-empty");
    let fixture = std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/empty.psd");
    let output = Command::new(bin())
        .env("XDG_DATA_HOME", tmp.path().join("xdg-data"))
        .args(["job", "run", &fixture.to_string_lossy()])
        .output()
        .expect("run CLI");
    assert!(!output.status.success());
}

#[test]
fn job_run_accepts_valid_psd() {
    let tmp = TempTestDir::new("run-valid");
    let fixture =
        std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    let output = Command::new(bin())
        .env("XDG_DATA_HOME", tmp.path().join("xdg-data"))
        .env("EFFECTCRAFT_TRANSPORT", "fake")
        .args(["job", "run", &fixture.to_string_lossy()])
        .output()
        .expect("run CLI");
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(output.status.success(), "stderr: {stderr}");
    let stdout = String::from_utf8_lossy(&output.stdout);
    assert!(stdout.contains("queued"), "stdout: {stdout}");
}

#[test]
fn job_run_prepares_ecproj_in_xdg_without_rendering() {
    let tmp = TempTestDir::new("run-prepares-scene");
    let fixture =
        std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    let xdg = tmp.path().join("xdg");
    let output = Command::new(bin())
        .current_dir(tmp.path())
        .env("XDG_DATA_HOME", &xdg)
        .env("EFFECTCRAFT_TRANSPORT", "fake")
        .args(["job", "run", &fixture.to_string_lossy()])
        .output()
        .expect("run");
    assert!(
        output.status.success(),
        "{}",
        String::from_utf8_lossy(&output.stderr)
    );
    let stdout = String::from_utf8_lossy(&output.stdout);
    let scene = stdout
        .lines()
        .find_map(|line| line.trim().strip_prefix("scene:  "))
        .expect("scene output");
    let scene = std::path::Path::new(scene);
    assert!(scene.starts_with(&xdg), "{}", scene.display());
    assert!(scene.is_file(), "{}", scene.display());
    assert!(!tmp.path().join(".debug").exists());
    let mp4 = stdout
        .lines()
        .find_map(|line| line.trim().strip_prefix("output: "))
        .expect("output path");
    assert!(!std::path::Path::new(mp4).exists());
}

#[test]
fn job_run_reports_preparation_failure() {
    let tmp = TempTestDir::new("run-preparation-fails");
    let fixture =
        std::path::Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    let output = Command::new(bin())
        .current_dir(tmp.path())
        .env("XDG_DATA_HOME", tmp.path().join("xdg"))
        .env("EFFECTCRAFT_TRANSPORT", "mcp-stdio")
        .env("PATH", tmp.path())
        .args(["job", "run", &fixture.to_string_lossy()])
        .output()
        .expect("run");
    let stderr = String::from_utf8_lossy(&output.stderr);
    assert!(
        !output.status.success(),
        "preparation unexpectedly succeeded"
    );
    assert!(stderr.contains("preparation failed"), "{stderr}");
    assert!(!String::from_utf8_lossy(&output.stdout).contains("queued"));
    let list = Command::new(bin())
        .env("XDG_DATA_HOME", tmp.path().join("xdg"))
        .args(["job", "list"])
        .output()
        .expect("list");
    assert!(String::from_utf8_lossy(&list.stdout).contains("failed"));
}
