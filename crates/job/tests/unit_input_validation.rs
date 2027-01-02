use psd_job::{
    CapabilitiesJobRun, JobConfigVO, JobOperationVO, JobRegistry, JobRequestVO, JobStatusVO,
    contract_job_protocol::IJobRunProtocol,
};
use std::path::Path;

/// Helper: assert the error message contains `needle` (case-insensitive).
fn assert_err_contains(err: &str, needle: &str) {
    assert!(
        err.to_lowercase().contains(needle.to_lowercase().as_str()),
        "expected error to contain {needle:?}, got: {err}"
    );
}

#[test]
fn rejects_missing_file_and_directory_without_creating_a_job() {
    let registry = JobRegistry::new();
    let config = JobConfigVO::default();
    let root = Path::new(env!("CARGO_MANIFEST_DIR"));
    for path in [root.join("nonexistent-input.psd"), root.to_path_buf()] {
        let request = JobRequestVO::run(path.to_string_lossy().into_owned());
        let err = CapabilitiesJobRun::new()
            .run_job(&registry, &request, &config)
            .unwrap_err();
        assert_err_contains(&err.to_string(), "not an existing file");
        assert!(registry.snapshot().is_empty());
    }
}

#[test]
fn rejects_wrong_extension_with_temp_dir_raii() {
    let registry = JobRegistry::new();
    let config = JobConfigVO::default();
    // One temp root per test; files are auto-cleaned when the TempDir drops.
    let tmp_root = tempfile::TempDir::new().expect("temp dir should be created");
    for name in ["image.png", "doc.pdf", "text.txt"] {
        let path = tmp_root.path().join(format!("psd-timelapse-reject-{name}"));
        std::fs::write(&path, b"not a real psd").expect("write temp fixture");
        let request = JobRequestVO::run(path.to_string_lossy().into_owned());
        let err = CapabilitiesJobRun::new()
            .run_job(&registry, &request, &config)
            .unwrap_err();
        assert_err_contains(&err.to_string(), "must have .psd extension");
        assert!(registry.snapshot().is_empty());
    }
}

#[test]
fn existing_file_is_queued_hermetic_with_explicit_output_dir() {
    let registry = JobRegistry::new();
    // Explicit output_dir so run_job never touches the real XDG data dir.
    let tmp_dir = tempfile::TempDir::new().expect("temp dir should be created");
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    let request = JobRequestVO::run(path.to_string_lossy().into_owned());
    let run = CapabilitiesJobRun::new()
        .run_job(
            &registry,
            &request,
            &JobConfigVO {
                output_dir: Some(tmp_dir.path().to_string_lossy().into_owned()),
                ..Default::default()
            },
        )
        .unwrap();
    assert_eq!(run.status, JobStatusVO::Queued);
    assert_eq!(registry.snapshot().len(), 1);
    // RAII: tmp_dir dropped here — all contents auto-cleaned.
}

#[test]
fn rejects_missing_input_path() {
    let registry = JobRegistry::new();
    let config = JobConfigVO::default();
    let request = JobRequestVO {
        operation: JobOperationVO::Run,
        input_path: None,
        job_id: None,
        render_format: None,
        frame: None,
        transport: None,
    };
    let err = CapabilitiesJobRun::new()
        .run_job(&registry, &request, &config)
        .unwrap_err();
    assert_err_contains(&err.to_string(), "input_path on the request");
    assert!(registry.snapshot().is_empty());
}

#[test]
fn rejects_non_run_operation() {
    let registry = JobRegistry::new();
    let config = JobConfigVO::default();
    let request = JobRequestVO {
        operation: JobOperationVO::List,
        input_path: None,
        job_id: None,
        render_format: None,
        frame: None,
        transport: None,
    };
    let err = CapabilitiesJobRun::new()
        .run_job(&registry, &request, &config)
        .unwrap_err();
    assert_err_contains(&err.to_string(), "run_job requires JobOperationVO::Run");
    assert!(registry.snapshot().is_empty());
}

#[test]
fn accepts_uppercase_psd_extension() {
    let registry = JobRegistry::new();
    let tmp_dir = tempfile::TempDir::new().expect("temp dir should be created");
    // .PSD extension should be accepted (case-insensitive check).
    let path = tmp_dir.path().join("photo.PSD");
    std::fs::write(&path, b"fake psd content").expect("write PSD fixture");
    let request = JobRequestVO::run(path.to_string_lossy().into_owned());
    let run = CapabilitiesJobRun::new()
        .run_job(
            &registry,
            &request,
            &JobConfigVO {
                output_dir: Some(tmp_dir.path().to_string_lossy().into_owned()),
                ..Default::default()
            },
        )
        .unwrap();
    assert_eq!(run.status, JobStatusVO::Queued);
    assert_eq!(registry.snapshot().len(), 1);
    // RAII: tmp_dir dropped here.
}

#[test]
fn rejects_directory_named_like_psd() {
    let registry = JobRegistry::new();
    let tmp_dir = tempfile::TempDir::new().expect("temp dir should be created");
    // A directory named foo.psd fails the existing-file check.
    let path = tmp_dir.path().join("foo.psd");
    std::fs::create_dir(&path).expect("create dir fixture");
    let request = JobRequestVO::run(path.to_string_lossy().into_owned());
    let err = CapabilitiesJobRun::new()
        .run_job(&registry, &request, &JobConfigVO::default())
        .unwrap_err();
    assert_err_contains(&err.to_string(), "not an existing file");
}

#[test]
fn xdg_default_output_path_derivation() {
    // With output_dir: None, the run derives the output root from the
    // XDG data dir: ~/.local/share/psd-timelapse/<stem>-<timestamp>/.
    // Verify via XDGPaths (the same resolution path used by run_job).
    let root = psd_shared::taxonomy_xdg_paths_vo::XDGPaths::psd_output_dir("xdgtest", None);
    let display = root.to_string_lossy();
    assert!(
        display.contains("xdgtest"),
        "expected stem in XDG output dir: {display}"
    );
    // The dir name is <stem>-<timestamp>, so it contains '-'.
    assert!(
        display.contains('-'),
        "expected '-' separator in XDG output dir: {display}"
    );

    // Exercise run_job with output_dir: None and assert the resulting
    // output_path begins with the expected XDG data dir prefix.
    let registry = JobRegistry::new();
    let input_dir = tempfile::TempDir::new().expect("temp input dir");
    let input_path = input_dir.path().join("xdg-run.psd");
    std::fs::write(&input_path, b"fake psd content").expect("write PSD fixture");

    let data_dir = psd_shared::taxonomy_xdg_paths_vo::XDGPaths::data_dir()
        .to_string_lossy()
        .into_owned();

    let request = JobRequestVO::run(input_path.to_string_lossy().into_owned());
    let run = CapabilitiesJobRun::new()
        .run_job(
            &registry,
            &request,
            &JobConfigVO {
                output_dir: None,
                ..Default::default()
            },
        )
        .expect("run_job with XDG default output dir");
    assert!(
        run.output_path.0.starts_with(&data_dir),
        "output_path {0} should start with XDG data dir {data_dir}",
        run.output_path.0
    );
}
