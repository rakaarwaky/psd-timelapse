//! Unit tests for `CapabilitiesJobRender` and `JobOperationVO::Render` dispatch.

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use psd_job::{
    CapabilitiesJobCancel, CapabilitiesJobList, CapabilitiesJobRender, CapabilitiesJobRun,
    CapabilitiesJobStatus, IJobAggregate, JobConfigVO, JobError, JobId, JobOperationVO,
    JobOrchestrator, JobProgressVO, JobRegistry, JobRequestVO, JobResponseVO, JobRunVO,
    JobStatusVO, RenderFormatVO,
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
    last_format: Mutex<Option<Option<String>>>,
}

impl StubRenderProtocol {
    fn new(expected_job_id: JobId) -> Self {
        Self {
            expected_job_id,
            last_format: Mutex::new(None),
        }
    }
}

impl IJobRenderProtocol for StubRenderProtocol {
    fn render_job(
        &self,
        registry: &dyn psd_job::contract_job_protocol::IJobRegistryProtocol,
        job_id: JobId,
        format: Option<&str>,
        frame: Option<u32>,
    ) -> Result<JobRunVO, JobError> {
        let _ = frame;
        assert_eq!(job_id, self.expected_job_id);
        *self
            .last_format
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner()) = Some(format.map(str::to_owned));
        registry.update_progress(
            &job_id,
            JobStatusVO::Completed,
            JobProgressVO::new(job_id, "rendered", 100, "stub render complete"),
            None,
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
        .render_job(&registry, unknown_id, None, None)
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
            .render_job(&registry, job_id, None, None)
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
        .render_job(&registry, job_id, None, None)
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
        .render_job(&registry, job_id, None, None)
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
        .render_with_executable(
            &registry,
            job_id,
            "nonexistent-effectcraft-cli-binary",
            None,
            None,
        )
        .unwrap_err();
    let message = err.to_string();
    assert!(
        message.contains("nonexistent-effectcraft-cli-binary"),
        "got: {err}"
    );
    assert!(
        message.contains(psd_compositor::utility_effectcraft_spawn::EFFECTCRAFT_CLI_NOT_FOUND),
        "got: {err}"
    );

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
         if [ \"$#\" -ne 8 ]; then\n\
           printf 'expected 8 args, got %s\\n' \"$#\" >&2\n\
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
         if [ \"$6\" != \"--format\" ] || [ \"$7\" != \"h264\" ] || [ \"$8\" != \"--progress\" ]; then\n\
           printf 'unexpected format/progress args: %s %s %s\\n' \"$6\" \"$7\" \"$8\" >&2\n\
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
        .render_with_executable(
            &registry,
            job_id,
            script_path.to_str().expect("utf8 path"),
            None,
            None,
        )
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
fn render_with_frame_forces_png_format_and_frame_range_args() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, ecproj_path) = setup_queued_job(tmp.path(), true);
    let expected_frames_dir = tmp.path().join("frames");
    let expected_out = expected_frames_dir.join("sample.png");

    // Frame render: 12 args (adds --start N --end N over the 8-arg form)
    let script_body = format!(
        "#!/bin/sh
\
         if [ \"$#\" -ne 12 ]; then
\
           printf 'expected 12 args, got %s\n' \"$#\" >&2
\
           exit 1
\
         fi
\
         if [ \"$1\" != \"--project\" ] || [ \"$2\" != \"{ecproj}\" ]; then
\
           printf 'unexpected project arg: $1 $2\n' >&2
\
           exit 1
\
         fi
\
         if [ \"$3\" != \"render\" ]; then
\
           printf 'unexpected subcommand: $3\n' >&2
\
           exit 1
\
         fi
\
         if [ \"$4\" != \"--out\" ] || [ \"$5\" != \"{out}\" ]; then
\
           printf 'unexpected out arg: $4 $5\n' >&2
\
           exit 1
\
         fi
\
         if [ \"$6\" != \"--format\" ] || [ \"$7\" != \"png\" ]; then
\
           printf 'frame render must use png format, got: $6 $7\n' >&2
\
           exit 1
\
         fi
\
         if [ \"$8\" != \"--start\" ] || [ \"$9\" != \"5\" ] || [ \"${{10}}\" != \"--end\" ] || [ \"${{11}}\" != \"5\" ]; then
\
           printf 'unexpected frame range: $8 $9 ${{10}} ${{11}}\n' >&2
\
           exit 1
\
         fi
\
         if [ \"${{12}}\" != \"--progress\" ]; then
\
           printf 'unexpected trailing arg: ${{12}}\n' >&2
\
           exit 1
\
         fi
\
         printf 'fake-png' > \"$5\"
\
         exit 0
",
        ecproj = ecproj_path.display(),
        out = expected_out.display(),
    );
    let script_path = write_executable_script(tmp.path(), "fake-frame-cli.sh", &script_body, 0o755);

    let run = CapabilitiesJobRender::new()
        .render_with_executable(
            &registry,
            job_id,
            script_path.to_str().expect("utf8 path"),
            Some("mp4"), // user requested mp4, but --frame forces png
            Some(5),
        )
        .expect("render with frame should succeed");

    assert_eq!(run.status, JobStatusVO::Completed);
    let out_path = Path::new(&run.output_path.0);
    assert_eq!(out_path, expected_frames_dir.as_path());
    assert_eq!(fs::read(&expected_out).expect("read frame"), b"fake-png");
}

#[cfg(unix)]
#[test]
fn render_uses_configured_video_format_override() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, ecproj_path) = setup_queued_job(tmp.path(), true);
    let expected_frames_dir = tmp.path().join("frames");
    let expected_out = expected_frames_dir.join("sample.png");

    let script_body = format!(
        "#!/bin/sh\n\
         if [ \"$#\" -ne 8 ]; then\n\
           printf 'expected 8 args, got %s\\n' \"$#\" >&2\n\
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
         if [ \"$6\" != \"--format\" ] || [ \"$7\" != \"png\" ] || [ \"$8\" != \"--progress\" ]; then\n\
           printf 'unexpected format/progress args: %s %s %s\\n' \"$6\" \"$7\" \"$8\" >&2\n\
           exit 1\n\
         fi\n\
         printf 'png-frame' > \"${{5%.png}}_00000.png\"\n\
         exit 0\n",
        ecproj = ecproj_path.display(),
        out = expected_out.display(),
    );
    let script_path = write_executable_script(tmp.path(), "fake-png-cli.sh", &script_body, 0o755);

    let config = JobConfigVO {
        video_format: Some("png-sequence".to_owned()),
        ..Default::default()
    };
    let run = CapabilitiesJobRender::with_config(&config)
        .render_with_executable(
            &registry,
            job_id,
            script_path.to_str().expect("utf8 path"),
            None,
            None,
        )
        .expect("render with png-sequence should succeed");

    assert_eq!(run.status, JobStatusVO::Completed);
    assert_eq!(Path::new(&run.output_path.0), expected_frames_dir.as_path());
    assert!(expected_frames_dir.is_dir());
    assert_eq!(
        fs::read(expected_frames_dir.join("sample_00000.png")).expect("read frame"),
        b"png-frame"
    );
}

#[cfg(unix)]
#[test]
fn render_png_sequence_creates_frames_dir_and_updates_output_path() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, ecproj_path) = setup_queued_job(tmp.path(), true);
    let expected_frames_dir = tmp.path().join("frames");
    let expected_out = expected_frames_dir.join("sample.png");

    let script_body = format!(
        "#!/bin/sh\n\
         if [ \"$1\" != \"--project\" ] || [ \"$2\" != \"{ecproj}\" ]; then\n\
           printf 'unexpected project: %s %s\\n' \"$1\" \"$2\" >&2\n\
           exit 1\n\
         fi\n\
         if [ \"$3\" != \"render\" ] || [ \"$4\" != \"--out\" ] || [ \"$5\" != \"{out}\" ]; then\n\
           printf 'unexpected out: %s %s %s\\n' \"$3\" \"$4\" \"$5\" >&2\n\
           exit 1\n\
         fi\n\
         if [ \"$6\" != \"--format\" ] || [ \"$7\" != \"png\" ]; then\n\
           printf 'unexpected format: %s %s\\n' \"$6\" \"$7\" >&2\n\
           exit 1\n\
         fi\n\
         printf 'frame0' > \"${{5%.png}}_00000.png\"\n\
         printf 'frame1' > \"${{5%.png}}_00001.png\"\n\
         exit 0\n",
        ecproj = ecproj_path.display(),
        out = expected_out.display(),
    );
    let script_path =
        write_executable_script(tmp.path(), "fake-png-seq-cli.sh", &script_body, 0o755);

    let run = CapabilitiesJobRender::new()
        .render_with_executable(
            &registry,
            job_id,
            script_path.to_str().expect("utf8 path"),
            Some("png-sequence"),
            None,
        )
        .expect("png-sequence render should succeed");

    assert_eq!(run.status, JobStatusVO::Completed);
    assert_eq!(Path::new(&run.output_path.0), expected_frames_dir.as_path());
    assert!(expected_frames_dir.is_dir());
    assert_eq!(
        fs::read(expected_frames_dir.join("sample_00000.png")).expect("frame 0"),
        b"frame0"
    );
    assert_eq!(
        fs::read(expected_frames_dir.join("sample_00001.png")).expect("frame 1"),
        b"frame1"
    );
}

#[test]
fn render_format_parse_is_case_insensitive_and_trimmed() {
    assert_eq!(RenderFormatVO::parse("MP4").unwrap(), RenderFormatVO::Mp4);
    assert_eq!(RenderFormatVO::parse("H264").unwrap(), RenderFormatVO::Mp4);
    assert_eq!(RenderFormatVO::parse(" mP4 ").unwrap(), RenderFormatVO::Mp4);
    assert_eq!(
        RenderFormatVO::parse("PNG-SEQUENCE").unwrap(),
        RenderFormatVO::PngSequence
    );
    assert_eq!(
        RenderFormatVO::parse("PNG").unwrap(),
        RenderFormatVO::PngSequence
    );
    assert_eq!(
        RenderFormatVO::parse(" Png_Sequence ").unwrap(),
        RenderFormatVO::PngSequence
    );
}

#[cfg(unix)]
#[test]
fn render_explicit_format_overrides_configured_video_format() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, ecproj_path) = setup_queued_job(tmp.path(), true);
    let expected_out = tmp.path().join("sample.mp4");

    let script_body = format!(
        "#!/bin/sh\n\
         if [ \"$#\" -ne 8 ] || [ \"$1\" != \"--project\" ] || [ \"$2\" != \"{ecproj}\" ] || \
            [ \"$3\" != \"render\" ] || [ \"$4\" != \"--out\" ] || [ \"$5\" != \"{out}\" ] || \
            [ \"$6\" != \"--format\" ] || [ \"$7\" != \"h264\" ] || [ \"$8\" != \"--progress\" ]; then\n\
           exit 1\n\
         fi\n\
         printf 'fake-mp4' > \"$5\"\n",
        ecproj = ecproj_path.display(),
        out = expected_out.display(),
    );
    let script_path =
        write_executable_script(tmp.path(), "fake-override-cli.sh", &script_body, 0o755);

    let config = JobConfigVO {
        video_format: Some("png-sequence".to_owned()),
        ..Default::default()
    };
    let run = CapabilitiesJobRender::with_config(&config)
        .render_with_executable(
            &registry,
            job_id,
            script_path.to_str().expect("utf8 path"),
            Some("mp4"),
            None,
        )
        .expect("explicit mp4 should override config png-sequence");

    assert_eq!(run.status, JobStatusVO::Completed);
    assert_eq!(Path::new(&run.output_path.0), expected_out.as_path());
}

#[cfg(unix)]
#[test]
fn render_accepts_format_aliases() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    for (alias, expected_ec_fmt, is_frames) in [
        ("h264", "h264", false),
        ("png_sequence", "png", true),
        ("png", "png", true),
    ] {
        let tmp = TempDir::new().expect("temp dir");
        let (registry, job_id, _) = setup_queued_job(tmp.path(), true);
        let script_body = format!(
            "#!/bin/sh\n\
             if [ \"$6\" != \"--format\" ] || [ \"$7\" != \"{expected_ec_fmt}\" ]; then\n\
               printf 'expected --format {expected_ec_fmt}, got %s %s\\n' \"$6\" \"$7\" >&2\n\
               exit 1\n\
             fi\n\
             printf 'ok' > \"$5\"\n"
        );
        let script_path =
            write_executable_script(tmp.path(), "fake-alias-cli.sh", &script_body, 0o755);

        let run = CapabilitiesJobRender::new()
            .render_with_executable(
                &registry,
                job_id,
                script_path.to_str().expect("utf8 path"),
                Some(alias),
                None,
            )
            .unwrap_or_else(|e| panic!("alias {alias} should succeed: {e}"));

        assert_eq!(run.status, JobStatusVO::Completed);
        if is_frames {
            assert_eq!(Path::new(&run.output_path.0), tmp.path().join("frames"));
        } else {
            assert_eq!(Path::new(&run.output_path.0), tmp.path().join("sample.mp4"));
        }
    }
}

#[test]
fn render_png_sequence_fails_when_frames_dir_cannot_be_created() {
    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), true);
    // Create a regular file at `<work_dir>/frames` so `create_dir_all` fails.
    fs::write(tmp.path().join("frames"), b"not-a-dir").expect("write blocking file");

    let err = CapabilitiesJobRender::new()
        .render_with_executable(
            &registry,
            job_id,
            "effectcraft-cli",
            Some("png-sequence"),
            None,
        )
        .unwrap_err();
    assert!(
        err.to_string()
            .contains("failed to create frames directory"),
        "got: {err}"
    );
    let updated = registry.get(&job_id).expect("job still in registry");
    assert_eq!(updated.status, JobStatusVO::Failed);
    assert!(updated.error.is_some());
}

#[test]
fn render_rejects_unsupported_format_and_preserves_queued() {
    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), true);

    let err = CapabilitiesJobRender::new()
        .render_with_executable(&registry, job_id, "effectcraft-cli", Some("avi"), None)
        .unwrap_err();
    let msg = err.to_string();
    assert!(
        msg.contains("unsupported render format 'avi'"),
        "got: {msg}"
    );
    assert!(msg.contains("mp4, png-sequence"), "got: {msg}");

    let preserved = registry.get(&job_id).expect("job still in registry");
    assert_eq!(preserved.status, JobStatusVO::Queued);
    assert!(preserved.error.is_none());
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
        .render_with_executable(
            &registry,
            job_id,
            script_path.to_str().expect("utf8 path"),
            None,
            None,
        )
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
        .render_with_executable(
            &registry,
            job_id,
            script_path.to_str().expect("utf8 path"),
            None,
            None,
        )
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
        .render_with_executable(
            &registry,
            job_id,
            script_path.to_str().expect("utf8 path"),
            None,
            None,
        )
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
        None,
        None,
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
    let stub = Arc::new(StubRenderProtocol::new(job_id));

    let orchestrator = JobOrchestrator::new(
        Arc::new(CapabilitiesJobRun::new()),
        Arc::new(CapabilitiesJobList::new()),
        Arc::new(CapabilitiesJobStatus::new()),
        Arc::new(CapabilitiesJobCancel::new()),
        stub.clone(),
        registry,
        JobConfigVO::default(),
    );

    let err = orchestrator
        .execute(JobRequestVO {
            operation: JobOperationVO::Render,
            input_path: None,
            job_id: None,
            render_format: None,
            frame: None,
        })
        .unwrap_err();
    assert!(
        err.to_string()
            .contains("render operation requires a job_id"),
        "got: {err}"
    );

    let resp = orchestrator
        .execute(JobRequestVO::render(
            job_id,
            Some("png-sequence".to_owned()),
        ))
        .expect("orchestrator render should succeed");
    match resp {
        JobResponseVO::Rendered(run) => {
            assert_eq!(run.job_id, job_id);
            assert_eq!(run.status, JobStatusVO::Completed);
        }
        other => panic!("expected JobResponseVO::Rendered, got {other:?}"),
    }
    assert_eq!(
        *stub
            .last_format
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner()),
        Some(Some("png-sequence".to_owned()))
    );
}

#[test]
fn parse_progress_line_extracts_done_and_total() {
    use psd_job::capabilities_job_render::parse_progress_line;

    assert_eq!(
        parse_progress_line("progress 5 100 1.2 22.8"),
        Some((5, 100))
    );
    assert_eq!(parse_progress_line("progress 0 60 0.0 -"), Some((0, 60)));
    assert_eq!(parse_progress_line("progress 0 0 0.0 -"), Some((0, 0)));
    assert_eq!(
        parse_progress_line("  progress   5   100  "),
        Some((5, 100))
    );
    assert_eq!(parse_progress_line(""), None);
    assert_eq!(parse_progress_line("progress"), None);
    assert_eq!(parse_progress_line("progress 5"), None);
    assert_eq!(parse_progress_line("progress 5 bad"), None);
    assert_eq!(parse_progress_line("not progress"), None);
    assert_eq!(parse_progress_line("progress bad 100"), None);
    assert_eq!(parse_progress_line("progress -1 100"), None);
    assert_eq!(parse_progress_line("progress 5.0 100"), None);
    assert_eq!(
        parse_progress_line("progress 18446744073709551616 100"),
        None
    );
}

#[cfg(unix)]
#[test]
fn render_updates_live_progress_in_registry_during_encode() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), true);
    let registry = Arc::new(registry);
    let gate_file = tmp.path().join("gate");

    let script_body = format!(
        "#!/bin/sh\n\
         printf 'progress 50 100 1.0 1.0\\n' >&2\n\
         i=0\n\
         while [ ! -f \"{gate}\" ] && [ \"$i\" -lt 500 ]; do\n\
           sleep 0.02\n\
           i=$((i + 1))\n\
         done\n\
         printf 'fake-mp4' > \"$5\"\n",
        gate = gate_file.display(),
    );
    let script_path =
        write_executable_script(tmp.path(), "fake-progress-cli.sh", &script_body, 0o755);

    let reg_bg = Arc::clone(&registry);
    let exe = script_path.to_str().expect("utf8 path").to_owned();
    let handle = std::thread::spawn(move || {
        CapabilitiesJobRender::new().render_with_executable(
            reg_bg.as_ref(),
            job_id,
            &exe,
            None,
            None,
        )
    });

    // Poll until live progress reflects `rendering` at exact scaled 54% while child is running.
    let mut observed: Option<JobProgressVO> = None;
    for _ in 0..250 {
        if let Some(run) = registry.get(&job_id)
            && run.status == JobStatusVO::Running
            && let Some(prog) = run.progress
            && prog.stage.0 == "rendering"
            && prog.percent > 10
        {
            observed = Some(prog);
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(20));
    }
    fs::write(&gate_file, b"go").expect("release gate");

    let run = handle
        .join()
        .expect("render thread")
        .expect("render should succeed");
    let prog = observed.expect("expected registry to reflect live rendering progress before exit");
    assert_eq!(prog.percent, 54);
    assert_eq!(prog.message, "rendering mp4 (50/100 frames)");
    assert_eq!(run.status, JobStatusVO::Completed);
}

#[cfg(unix)]
#[test]
fn render_progress_handles_zero_total_clamping_and_non_monotonic_lines() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), true);
    let registry = Arc::new(registry);
    let gate_file = tmp.path().join("gate");

    // Emit total=0 (ignored), 80/100 (81%), non-monotonic 20/100 (ignored),
    // and done>total 200/100 (clamped to 99%).
    let script_body = format!(
        "#!/bin/sh\n\
         printf 'progress 1 0 0.1 -\\n' >&2\n\
         printf 'progress 80 100 0.5 0.1\\n' >&2\n\
         printf 'progress 20 100 0.6 0.4\\n' >&2\n\
         printf 'progress 200 100 0.9 0.0\\n' >&2\n\
         i=0\n\
         while [ ! -f \"{gate}\" ] && [ \"$i\" -lt 500 ]; do\n\
           sleep 0.02\n\
           i=$((i + 1))\n\
         done\n\
         printf 'fake-mp4' > \"$5\"\n",
        gate = gate_file.display(),
    );
    let script_path = write_executable_script(tmp.path(), "fake-clamp-cli.sh", &script_body, 0o755);

    let reg_bg = Arc::clone(&registry);
    let exe = script_path.to_str().expect("utf8 path").to_owned();
    let handle = std::thread::spawn(move || {
        CapabilitiesJobRender::new().render_with_executable(
            reg_bg.as_ref(),
            job_id,
            &exe,
            None,
            None,
        )
    });

    let mut observed: Option<JobProgressVO> = None;
    for _ in 0..250 {
        if let Some(run) = registry.get(&job_id)
            && run.status == JobStatusVO::Running
            && let Some(prog) = run.progress
            && prog.percent == 99
        {
            observed = Some(prog);
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(20));
    }
    fs::write(&gate_file, b"go").expect("release gate");

    let run = handle
        .join()
        .expect("render thread")
        .expect("render should succeed");
    let prog = observed.expect("expected clamped 99% progress before exit");
    assert_eq!(prog.percent, 99);
    assert_eq!(run.status, JobStatusVO::Completed);
}

#[cfg(unix)]
#[test]
fn render_failure_preserves_last_known_progress_instead_of_resetting_to_zero() {
    let _guard = SCRIPT_EXEC_LOCK
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());

    let tmp = TempDir::new().expect("temp dir");
    let (registry, job_id, _) = setup_queued_job(tmp.path(), true);
    let registry = Arc::new(registry);
    let gate_file = tmp.path().join("gate");

    // Emit 62/100 frames (scaled to 65%), wait for the gate, then fail like
    // an interrupted render that exits non-zero.
    let script_body = format!(
        "#!/bin/sh\n\
         printf 'progress 62 100 0.5 0.1\\n' >&2\n\
         i=0\n\
         while [ ! -f \"{gate}\" ] && [ \"$i\" -lt 500 ]; do\n\
           sleep 0.02\n\
           i=$((i + 1))\n\
         done\n\
         printf 'render interrupted by signal\\n' >&2\n\
         exit 1\n",
        gate = gate_file.display(),
    );
    let script_path = write_executable_script(
        tmp.path(),
        "interrupted-progress-cli.sh",
        &script_body,
        0o755,
    );

    let reg_bg = Arc::clone(&registry);
    let exe = script_path.to_str().expect("utf8 path").to_owned();
    let handle = std::thread::spawn(move || {
        CapabilitiesJobRender::new().render_with_executable(
            reg_bg.as_ref(),
            job_id,
            &exe,
            None,
            None,
        )
    });

    // Wait until the live progress snapshot reaches 65% before releasing the
    // script so the failure path sees a nonzero last-known percent.
    let mut observed_percent = 0;
    for _ in 0..250 {
        if let Some(run) = registry.get(&job_id)
            && run.status == JobStatusVO::Running
            && let Some(prog) = run.progress
            && prog.percent == 65
        {
            observed_percent = prog.percent;
            break;
        }
        std::thread::sleep(std::time::Duration::from_millis(20));
    }
    assert_eq!(
        observed_percent, 65,
        "expected live progress at 65% before failure"
    );
    fs::write(&gate_file, b"go").expect("release gate");

    let err = handle.join().expect("render thread").unwrap_err();
    assert!(
        err.to_string().contains("interrupted by signal"),
        "got: {err}"
    );

    let updated = registry.get(&job_id).expect("job still in registry");
    assert_eq!(updated.status, JobStatusVO::Failed);
    assert!(updated.error.is_some());
    let progress = updated.progress.expect("progress present");
    assert_eq!(progress.stage.0, "failed");
    assert_eq!(
        progress.percent, 65,
        "last-known progress must be preserved"
    );
}
