//! Unit tests for `CapabilitiesJobRender` and `JobOperationVO::Render` dispatch.

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use psd_job::{
    CapabilitiesJobCancel, CapabilitiesJobList, CapabilitiesJobRender, CapabilitiesJobRun,
    CapabilitiesJobStatus, IJobAggregate, JobConfigVO, JobError, JobId, JobOperationVO,
    JobOrchestrator, JobProgressVO, JobRegistry, JobRequestVO, JobResponseVO, JobRunVO,
    JobStatusVO,
    contract_job_protocol::{IJobRenderProtocol, IJobRunProtocol},
};
use tempfile::TempDir;

#[cfg(unix)]
static SCRIPT_EXEC_LOCK: Mutex<()> = Mutex::new(());

fn setup_queued_job(dir: &Path, create_ecproj: bool) -> (JobRegistry, JobId, PathBuf) {
    let registry = JobRegistry::new();
    let psd_path = dir.join("sample.psd");
    fs::write(&psd_path, b"psd").expect("write psd");

    let config = JobConfigVO {
        output_dir: Some(dir.to_string_lossy().into_owned()),
        ..Default::default()
    };
    let run = CapabilitiesJobRun::new()
        .run_job(
            &registry,
            &JobRequestVO::run(psd_path.to_string_lossy().into_owned()),
            &config,
        )
        .expect("run job");

    let ecproj_path = dir.join("psd-timelapse.ecproj");
    if create_ecproj {
        fs::write(&ecproj_path, b"{}").expect("write ecproj");
    }

    (registry, run.job_id, ecproj_path)
}

#[cfg(unix)]
fn write_executable_script(dir: &Path, name: &str, body: &str, mode: u32) -> PathBuf {
    use std::os::unix::fs::PermissionsExt;

    let tmp_path = dir.join(format!(".{name}.tmp"));
    let final_path = dir.join(name);
    fs::write(&tmp_path, body).expect("write temp script");
    let mut perms = fs::metadata(&tmp_path).expect("metadata").permissions();
    perms.set_mode(mode);
    fs::set_permissions(&tmp_path, perms).expect("chmod temp script");
    fs::rename(&tmp_path, &final_path).expect("rename script into place");
    final_path
}

struct StubRenderProtocol {
    expected_job_id: JobId,
}

impl IJobRenderProtocol for StubRenderProtocol {
    fn render_job(&self, registry: &JobRegistry, job_id: JobId) -> Result<JobRunVO, JobError> {
        assert_eq!(job_id, self.expected_job_id);
        registry.update_progress(
            &job_id,
            JobStatusVO::Completed,
            JobProgressVO::new(job_id, "rendered", 100, "stub render complete"),
            None,
        );
        registry
            .get(&job_id)
            .ok_or_else(|| JobError::not_found(job_id.to_string()))
    }
}

#[test]
fn render_rejects_missing_registry_entry() {
    let registry = JobRegistry::new();
    let unknown_id = JobId::generate();
    let err = CapabilitiesJobRender::new()
        .render_job(&registry, unknown_id)
        .unwrap_err();
    assert!(err.to_string().contains("not found"), "got: {err}");
}

#[test]
fn render_rejects_non_queued_job_and_preserves_status() {
    for status in [
        JobStatusVO::Completed,
        JobStatusVO::Running,
        JobStatusVO::Failed,
        JobStatusVO::Cancelled,
    ] {
        let tmp = TempDir::new().expect("temp dir");
        let (registry, job_id, _) = setup_queued_job(tmp.path(), true);
        registry.update_status(&job_id, status);

        let err = CapabilitiesJobRender::new()
            .render_job(&registry, job_id)
            .unwrap_err();
        assert!(
            err.to_string().contains("requires a queued job"),
            "status {status:?} got: {err}"
        );
        let preserved = registry.get(&job_id).expect("job still in registry");
        assert_eq!(preserved.status, status);
    }
}

#[test]
fn render_rejects_missing_ecproj_and_preserves_queued() {
    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), false);

    let err = CapabilitiesJobRender::new()
        .render_job(&registry, job_id)
        .unwrap_err();
    let err_str = err.to_string();
    assert!(
        err_str.contains("input .ecproj not found"),
        "got: {err_str}"
    );
    assert!(
        err_str.contains("scene preparation") || err_str.contains("psd-timelapse.ecproj"),
        "expected actionable hint, got: {err_str}"
    );

    let updated = registry.get(&job_id).expect("job still in registry");
    assert_eq!(updated.status, JobStatusVO::Queued);
    assert!(updated.error.is_none());
}

#[test]
fn render_rejects_directory_ecproj_and_preserves_queued() {
    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, ecproj_path) = setup_queued_job(tmp.path(), false);
    fs::create_dir(&ecproj_path).expect("create ecproj directory");

    let err = CapabilitiesJobRender::new()
        .render_job(&registry, job_id)
        .unwrap_err();
    assert!(
        err.to_string().contains("input .ecproj not found"),
        "got: {err}"
    );

    let updated = registry.get(&job_id).expect("job still in registry");
    assert_eq!(updated.status, JobStatusVO::Queued);
    assert!(updated.error.is_none());
}

#[test]
fn registry_try_transition_from_queued_is_atomic() {
    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), true);

    let first = registry.try_transition_from_queued(
        &job_id,
        JobProgressVO::new(job_id, "rendering", 10, "first"),
    );
    assert!(first.is_ok());
    assert_eq!(first.unwrap().status, JobStatusVO::Running);

    let second = registry.try_transition_from_queued(
        &job_id,
        JobProgressVO::new(job_id, "rendering", 10, "second"),
    );
    assert_eq!(second.unwrap_err(), Some(JobStatusVO::Running));
}

#[test]
fn render_maps_not_found_executable_to_path_error_and_marks_failed() {
    #[cfg(unix)]
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());
    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), true);

    let err = CapabilitiesJobRender::new()
        .render_with_executable(&registry, job_id, "nonexistent-effectcraft-cli-binary")
        .unwrap_err();
    assert!(err.to_string().contains("not found on PATH"), "got: {err}");

    let updated = registry.get(&job_id).expect("job still in registry");
    assert_eq!(updated.status, JobStatusVO::Failed);
    assert!(updated.error.is_some());
    assert_eq!(
        updated.progress.as_ref().map(|p| p.stage.0.as_str()),
        Some("failed")
    );
}

#[cfg(unix)]
#[test]
fn render_succeeds_with_fake_cli_and_marks_completed() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, ecproj_path) = setup_queued_job(tmp.path(), true);
    let expected_out = tmp.path().join("sample.mp4");

    let script_body = format!(
        "#!/bin/sh\n\
         if [ \"$#\" -ne 7 ]; then\n\
           printf 'expected 7 args, got %s\\n' \"$#\" >&2\n\
           exit 1\n\
         fi\n\
         if [ \"$1\" != \"--project\" ] || [ \"$2\" != \"{ecproj}\" ]; then\n\
           printf 'unexpected project arg: %s %s\\n' \"$1\" \"$2\" >&2\n\
           exit 1\n\
         fi\n\
         if [ \"$3\" != \"render\" ]; then\n\
           printf 'expected render subcommand, got %s\\n' \"$3\" >&2\n\
           exit 1\n\
         fi\n\
         if [ \"$4\" != \"--out\" ] || [ \"$5\" != \"{out}\" ]; then\n\
           printf 'unexpected out arg: %s %s\\n' \"$4\" \"$5\" >&2\n\
           exit 1\n\
         fi\n\
         if [ \"$6\" != \"--format\" ] || [ \"$7\" != \"h264\" ]; then\n\
           printf 'unexpected format arg: %s %s\\n' \"$6\" \"$7\" >&2\n\
           exit 1\n\
         fi\n\
         printf 'fake-mp4' > \"$5\"\n\
         exit 0\n",
        ecproj = ecproj_path.display(),
        out = expected_out.display(),
    );
    let script_path =
        write_executable_script(tmp.path(), "fake-effectcraft-cli.sh", &script_body, 0o755);

    let run = CapabilitiesJobRender::new()
        .render_with_executable(&registry, job_id, script_path.to_str().expect("utf8 path"))
        .expect("render should succeed");

    assert_eq!(run.status, JobStatusVO::Completed);
    assert!(run.error.is_none());
    let progress = run.progress.expect("progress present");
    assert_eq!(progress.stage.0, "rendered");
    assert_eq!(progress.percent, 100);

    let out_path = Path::new(&run.output_path.0);
    assert_eq!(out_path, expected_out.as_path());
    assert_eq!(out_path.extension().and_then(|s| s.to_str()), Some("mp4"));
    assert_eq!(fs::read(out_path).expect("read output"), b"fake-mp4");
}

#[cfg(unix)]
#[test]
fn render_uses_configured_video_format_override() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), true);

    let script_body = "#!/bin/sh\n\
         if [ \"$6\" != \"--format\" ] || [ \"$7\" != \"hevc\" ]; then\n\
           printf 'expected --format hevc, got %s %s\\n' \"$6\" \"$7\" >&2\n\
           exit 1\n\
         fi\n\
         printf 'hevc-mp4' > \"$5\"\n\
         exit 0\n";
    let script_path = write_executable_script(tmp.path(), "fake-hevc-cli.sh", script_body, 0o755);

    let config = JobConfigVO {
        video_format: Some("hevc".to_owned()),
        ..Default::default()
    };
    let run = CapabilitiesJobRender::with_config(&config)
        .render_with_executable(&registry, job_id, script_path.to_str().expect("utf8 path"))
        .expect("render with hevc should succeed");

    assert_eq!(run.status, JobStatusVO::Completed);
    assert_eq!(
        fs::read(&run.output_path.0).expect("read output"),
        b"hevc-mp4"
    );
}

#[cfg(unix)]
#[test]
fn render_handles_nonzero_exit_from_cli_and_marks_failed() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), true);

    let script_path = write_executable_script(
        tmp.path(),
        "failing-effectcraft-cli.sh",
        "#!/bin/sh\nprintf 'encoder exploded\\n' >&2\nexit 1\n",
        0o755,
    );

    let err = CapabilitiesJobRender::new()
        .render_with_executable(&registry, job_id, script_path.to_str().expect("utf8 path"))
        .unwrap_err();
    assert!(err.to_string().contains("encoder exploded"), "got: {err}");

    let updated = registry.get(&job_id).expect("job still in registry");
    assert_eq!(updated.status, JobStatusVO::Failed);
    assert!(updated.error.is_some());
}

#[cfg(unix)]
#[test]
fn render_handles_nonzero_exit_with_empty_stderr_fallback() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), true);

    let script_path = write_executable_script(
        tmp.path(),
        "silent-failing-cli.sh",
        "#!/bin/sh\nexit 2\n",
        0o755,
    );

    let err = CapabilitiesJobRender::new()
        .render_with_executable(&registry, job_id, script_path.to_str().expect("utf8 path"))
        .unwrap_err();
    assert!(
        err.to_string().contains("render exited with status"),
        "expected generic fallback message, got: {err}"
    );

    let updated = registry.get(&job_id).expect("job still in registry");
    assert_eq!(updated.status, JobStatusVO::Failed);
    assert!(updated.error.is_some());
}

#[cfg(unix)]
#[test]
fn render_handles_non_executable_script_permission_denied() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), true);

    let script_path =
        write_executable_script(tmp.path(), "nonexec-cli.sh", "#!/bin/sh\nexit 0\n", 0o644);

    let err = CapabilitiesJobRender::new()
        .render_with_executable(&registry, job_id, script_path.to_str().expect("utf8 path"))
        .unwrap_err();
    assert!(err.to_string().contains("failed to spawn"), "got: {err}");

    let updated = registry.get(&job_id).expect("job still in registry");
    assert_eq!(updated.status, JobStatusVO::Failed);
    assert!(updated.error.is_some());
}

#[cfg(unix)]
#[test]
fn render_fails_when_output_dir_is_unwritable() {
    use std::os::unix::fs::PermissionsExt;

    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let out_tmp = TempDir::new().expect("output temp dir");
    let bin_tmp = TempDir::new().expect("script temp dir");
    let (registry, job_id, _) = setup_queued_job(out_tmp.path(), true);

    let script_path = write_executable_script(
        bin_tmp.path(),
        "write-out-cli.sh",
        "#!/bin/sh\nprintf 'mp4' > \"$5\" 2>&1 || exit 1\n",
        0o755,
    );

    let mut ro_perms = fs::metadata(out_tmp.path())
        .expect("metadata")
        .permissions();
    ro_perms.set_mode(0o555);
    fs::set_permissions(out_tmp.path(), ro_perms).expect("chmod 0o555");

    let result = CapabilitiesJobRender::new().render_with_executable(
        &registry,
        job_id,
        script_path.to_str().expect("utf8 path"),
    );

    let mut rw_perms = fs::metadata(out_tmp.path())
        .expect("metadata")
        .permissions();
    rw_perms.set_mode(0o755);
    fs::set_permissions(out_tmp.path(), rw_perms).expect("restore 0o755");

    let err = result.unwrap_err();
    assert!(
        err.to_string().contains("render failed") || err.to_string().contains("render exited"),
        "got: {err}"
    );
    let updated = registry.get(&job_id).expect("job still in registry");
    assert_eq!(updated.status, JobStatusVO::Failed);
    assert!(updated.error.is_some());
}

#[test]
fn orchestrator_dispatches_render_request_and_requires_job_id() {
    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), true);
    let registry = Arc::new(registry);

    let orchestrator = JobOrchestrator::new(
        Arc::new(CapabilitiesJobRun::new()),
        Arc::new(CapabilitiesJobList::new()),
        Arc::new(CapabilitiesJobStatus::new()),
        Arc::new(CapabilitiesJobCancel::new()),
        Arc::new(StubRenderProtocol {
            expected_job_id: job_id,
        }),
        registry,
        JobConfigVO::default(),
    );

    let err = orchestrator
        .execute(JobRequestVO {
            operation: JobOperationVO::Render,
            input_path: None,
            job_id: None,
        })
        .unwrap_err();
    assert!(
        err.to_string()
            .contains("render operation requires a job_id"),
        "got: {err}"
    );

    let resp = orchestrator
        .execute(JobRequestVO::render(job_id))
        .expect("orchestrator render should succeed");
    match resp {
        JobResponseVO::Rendered(run) => {
            assert_eq!(run.job_id, job_id);
            assert_eq!(run.status, JobStatusVO::Completed);
        }
        other => panic!("expected JobResponseVO::Rendered, got {other:?}"),
    }
}
