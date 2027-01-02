//! Cross-process cancel and sequential-claim e2e (BE-S3-001, BE-S3-005,
//! SA-S4-002, BE-S5-001): a second CLI process cancels a running render and
//! the encoder child is terminated; a second render claim is rejected while
//! another job runs. Uses a gated fake `effectcraft-cli` so no real engine is
//! required; XDG_DATA_HOME isolates the ledger per test.

#![cfg(unix)]

use std::os::unix::fs::PermissionsExt;
use std::path::{Path, PathBuf};
use std::process::{Command, Output, Stdio};

fn bin() -> &'static str {
    env!("CARGO_BIN_EXE_psd-timelapse")
}

struct TempTestDir(PathBuf);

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

    fn path(&self) -> &Path {
        &self.0
    }
}

impl Drop for TempTestDir {
    fn drop(&mut self) {
        let _ = std::fs::remove_dir_all(&self.0);
    }
}

fn write_executable(path: &Path, body: &str) {
    std::fs::write(path, body).expect("write script");
    let mut perms = std::fs::metadata(path).expect("meta").permissions();
    perms.set_mode(0o755);
    std::fs::set_permissions(path, perms).expect("chmod");
}

/// Queue a job for the fixture copy and pre-create its per-job `.ecproj` so
/// the render skips auto-prepare (the fake CLI only implements `render`).
fn queue_job(tmp: &TempTestDir, xdg_data: &Path, tag: &str) -> (String, PathBuf) {
    let psd_path = tmp.path().join(format!("{tag}.psd"));
    let fixture_src =
        Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    std::fs::copy(&fixture_src, &psd_path).expect("copy fixture");

    let run_out = Command::new(bin())
        .env("XDG_DATA_HOME", xdg_data)
        .args(["job", "run", &psd_path.to_string_lossy()])
        .output()
        .expect("run job");
    assert!(
        run_out.status.success(),
        "job run must succeed: {}",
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
    let work_dir = Path::new(out_mp4).parent().expect("work dir");
    let scene_dir = work_dir.join(&job_id);
    std::fs::create_dir_all(&scene_dir).expect("create scene dir");
    std::fs::write(scene_dir.join("psd-timelapse.ecproj"), b"{}").expect("write ecproj");
    (job_id, PathBuf::from(out_mp4))
}

fn cli(xdg_data: &Path, args: &[&str]) -> Output {
    Command::new(bin())
        .env("XDG_DATA_HOME", xdg_data)
        .args(args)
        .output()
        .expect("run CLI")
}

fn wait_for_stage(xdg_data: &Path, job_id: &str, stage: &str) -> bool {
    for _ in 0..400 {
        let out = cli(xdg_data, &["job", "status", job_id]);
        let stdout = String::from_utf8_lossy(&out.stdout);
        if stdout.contains(&format!("stage={stage}")) {
            return true;
        }
        std::thread::sleep(std::time::Duration::from_millis(25));
    }
    false
}

#[test]
fn cancel_from_second_process_terminates_running_render_and_persists_cancelled() {
    let tmp = TempTestDir::new("cancel-running");
    let xdg_data = tmp.path().join("xdg-data");
    let fake_bin_dir = tmp.path().join("fake-bin");
    std::fs::create_dir_all(&xdg_data).expect("xdg dir");
    std::fs::create_dir_all(&fake_bin_dir).expect("bin dir");
    let (job_id, out_mp4) = queue_job(&tmp, &xdg_data, "sample");

    // Fake encoder: report progress, write a partial output, record its pid,
    // then wait for a gate that the test never releases — only cancellation
    // can end it promptly.
    let pid_file = tmp.path().join("child.pid");
    let gate_file = tmp.path().join("gate");
    let fake_cli = fake_bin_dir.join("effectcraft-cli");
    let script = format!(
        "#!/bin/sh\n\
         printf 'progress 45 100 1.0 1.0\\n' >&2\n\
         printf 'partial' > \"$5\"\n\
         printf '%s\\n' \"$$\" > \"{pid_file}.tmp\" && mv \"{pid_file}.tmp\" \"{pid_file}\"\n\
         i=0\n\
         while [ ! -f \"{gate}\" ] && [ \"$i\" -lt 600 ]; do\n\
           sleep 0.05\n\
           i=$((i + 1))\n\
         done\n\
         printf 'mp4' > \"$5\"\n",
        pid_file = pid_file.display(),
        gate = gate_file.display(),
    );
    write_executable(&fake_cli, &script);
    let path_env = format!(
        "{}:{}",
        fake_bin_dir.display(),
        std::env::var("PATH").unwrap_or_default()
    );

    let mut render_child = Command::new(bin())
        .env("XDG_DATA_HOME", &xdg_data)
        .env("PATH", &path_env)
        .args(["job", "render", &job_id, "--format", "mp4"])
        .stdout(Stdio::null())
        .stderr(Stdio::piped())
        .spawn()
        .expect("spawn job render");

    // Wait until the encoder child is live and the ledger says rendering.
    let mut child_pid = None;
    for _ in 0..400 {
        if let Ok(raw) = std::fs::read_to_string(&pid_file)
            && !raw.trim().is_empty()
        {
            child_pid = Some(raw.trim().to_owned());
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(25));
    }
    let child_pid = child_pid.expect("fake encoder pid file");
    assert!(
        wait_for_stage(&xdg_data, &job_id, "rendering"),
        "ledger must report rendering before cancel"
    );

    let mut telemetry_saved = false;
    for _ in 0..400 {
        let status = cli(&xdg_data, &["job", "status", &job_id]);
        if String::from_utf8_lossy(&status.stdout).contains("progress=50%") {
            telemetry_saved = true;
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(25));
    }
    assert!(
        telemetry_saved,
        "render telemetry must reach the ledger before cancellation"
    );

    // Cancel from a second CLI process.
    let cancel = cli(&xdg_data, &["job", "cancel", &job_id]);
    let cancel_stdout = String::from_utf8_lossy(&cancel.stdout);
    assert!(
        cancel.status.success() && cancel_stdout.contains("cancelled"),
        "cancel must succeed: {} / {cancel_stdout}",
        String::from_utf8_lossy(&cancel.stderr)
    );

    // The render process must notice the persisted Cancelled, terminate the
    // child, remove the partial output, and exit non-zero.
    let mut exited = None;
    for _ in 0..400 {
        if let Some(status) = render_child.try_wait().expect("try_wait") {
            exited = Some(status);
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(25));
    }
    let status = exited.expect("render must exit after cross-process cancel");
    assert!(!status.success(), "cancelled render must exit non-zero");
    let mut stderr = String::new();
    {
        use std::io::Read;
        render_child
            .stderr
            .take()
            .expect("stderr")
            .read_to_string(&mut stderr)
            .expect("read stderr");
    }
    assert!(
        stderr.contains("cancelled during render"),
        "render must report cancellation: {stderr}"
    );

    // Child terminated and reaped.
    let alive = Command::new("kill")
        .args(["-0", &child_pid])
        .stderr(Stdio::null())
        .status()
        .expect("check child pid");
    assert!(
        !alive.success(),
        "encoder child {child_pid} must be terminated on cancel"
    );
    // Partial output removed.
    assert!(
        !out_mp4.exists(),
        "partial output {} must be removed on cancel",
        out_mp4.display()
    );
    // Cancelled is terminal: status keeps reporting cancelled, never
    // resurrected by late progress/completion writes.
    let final_status = cli(&xdg_data, &["job", "status", &job_id]);
    let stdout = String::from_utf8_lossy(&final_status.stdout);
    assert!(
        stdout.contains("stage=cancelled"),
        "final status must stay cancelled: {stdout}"
    );
    std::fs::write(&gate_file, b"go").unwrap();
    let retry = Command::new(bin())
        .env("XDG_DATA_HOME", &xdg_data)
        .env("PATH", &path_env)
        .args(["job", "render", &job_id])
        .output()
        .expect("retry cancelled job");
    assert!(
        retry.status.success(),
        "retry failed: {}",
        String::from_utf8_lossy(&retry.stderr)
    );
    assert_eq!(std::fs::read(&out_mp4).unwrap(), b"mp4");
    let status = cli(&xdg_data, &["job", "status", &job_id]);
    assert!(String::from_utf8_lossy(&status.stdout).contains("stage=rendered"));
}

#[test]
fn second_render_claim_is_rejected_while_another_job_runs() {
    let tmp = TempTestDir::new("sequential-claim");
    let xdg_data = tmp.path().join("xdg-data");
    let fake_bin_dir = tmp.path().join("fake-bin");
    std::fs::create_dir_all(&xdg_data).expect("xdg dir");
    std::fs::create_dir_all(&fake_bin_dir).expect("bin dir");
    let (job_a, _) = queue_job(&tmp, &xdg_data, "alpha");
    let (job_b, _) = queue_job(&tmp, &xdg_data, "beta");

    let gate_file = tmp.path().join("gate");
    let fake_cli = fake_bin_dir.join("effectcraft-cli");
    let script = format!(
        "#!/bin/sh\n\
         i=0\n\
         while [ ! -f \"{gate}\" ] && [ \"$i\" -lt 600 ]; do\n\
           sleep 0.05\n\
           i=$((i + 1))\n\
         done\n\
         printf 'mp4' > \"$5\"\n",
        gate = gate_file.display(),
    );
    write_executable(&fake_cli, &script);
    let path_env = format!(
        "{}:{}",
        fake_bin_dir.display(),
        std::env::var("PATH").unwrap_or_default()
    );

    let render_a = Command::new(bin())
        .env("XDG_DATA_HOME", &xdg_data)
        .env("PATH", &path_env)
        .args(["job", "render", &job_a, "--format", "mp4"])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .expect("spawn render a");
    assert!(
        wait_for_stage(&xdg_data, &job_a, "rendering"),
        "job A must reach rendering"
    );

    // A second render (different job, same ledger) must be rejected.
    let render_b = Command::new(bin())
        .env("XDG_DATA_HOME", &xdg_data)
        .env("PATH", &path_env)
        .args(["job", "render", &job_b, "--format", "mp4"])
        .output()
        .expect("run render b");
    let stderr_b = String::from_utf8_lossy(&render_b.stderr);
    assert!(
        !render_b.status.success()
            && (stderr_b.contains("active render") || stderr_b.contains("already running")),
        "second claim must be rejected with queue-busy: {stderr_b}"
    );
    // Job B stays queued (retryable).
    let status_b = cli(&xdg_data, &["job", "status", &job_b]);
    assert!(
        String::from_utf8_lossy(&status_b.stdout).contains("stage=queued"),
        "job B must stay queued"
    );

    std::fs::write(&gate_file, b"go").expect("release gate");
    let out_a = render_a.wait_with_output().expect("wait render a");
    assert!(
        out_a.status.success(),
        "job A must complete: {}",
        String::from_utf8_lossy(&out_a.stderr)
    );
}
