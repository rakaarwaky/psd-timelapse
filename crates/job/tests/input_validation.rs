use psd_job::{
    CapabilitiesJobRun, JobConfigVO, JobRegistry, JobRequestVO, JobStatusVO,
    contract_job_protocol::IJobRunProtocol,
};
use std::path::Path;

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
        assert!(err.to_string().contains("not an existing file"));
        assert!(registry.snapshot().is_empty());
    }
}

#[test]
fn rejects_wrong_extension_without_creating_a_job() {
    let registry = JobRegistry::new();
    let config = JobConfigVO::default();
    let root = std::env::temp_dir();
    let bad_paths = ["test.png", "test.pdf", "test.txt"];
    for name in bad_paths {
        let path = root.join(format!("psd-timelapse-test-{name}"));
        std::fs::write(&path, b"not a real psd").expect("write temp fixture");
        let request = JobRequestVO::run(path.to_string_lossy().into_owned());
        let err = CapabilitiesJobRun::new()
            .run_job(&registry, &request, &config)
            .unwrap_err();
        assert!(
            err.to_string().contains("must have .psd extension"),
            "wrong extension for {name} must be rejected, got: {err}"
        );
        assert!(registry.snapshot().is_empty());
        std::fs::remove_file(&path).expect("cleanup temp fixture");
    }
}

#[test]
fn existing_file_is_queued() {
    let registry = JobRegistry::new();
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    let request = JobRequestVO::run(path.to_string_lossy().into_owned());
    let run = CapabilitiesJobRun::new()
        .run_job(&registry, &request, &JobConfigVO::default())
        .unwrap();
    assert_eq!(run.status, JobStatusVO::Queued);
    assert_eq!(registry.snapshot().len(), 1);
}
