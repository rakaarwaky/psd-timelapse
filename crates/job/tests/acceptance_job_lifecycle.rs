//! Acceptance test: job run → status lifecycle via the public API (AES704).

use psd_job::{
    CapabilitiesJobRun, CapabilitiesJobStatus, JobConfigVO, JobRegistry, JobRequestVO, JobStatusVO,
    contract_job_protocol::{IJobRunProtocol, IJobStatusProtocol},
};

#[test]
fn acceptance_run_queues_job_then_status_reports_queued() {
    let registry = JobRegistry::new();
    let config = JobConfigVO::default();

    // Create a temp PSD fixture
    let tmp_dir = tempfile::TempDir::new().expect("temp dir");
    let input_path = tmp_dir.path().join("acceptance.psd");
    std::fs::write(&input_path, b"fake psd").expect("write PSD");

    // Run job
    let request = JobRequestVO::run(input_path.to_string_lossy().into_owned());
    let run = CapabilitiesJobRun::new()
        .run_job(&registry, &request, &config)
        .expect("run job");

    assert_eq!(run.status, JobStatusVO::Queued);
    assert_eq!(registry.snapshot().len(), 1);

    // Query status
    let progress = CapabilitiesJobStatus::new()
        .status(&registry, run.job_id)
        .expect("status query");

    // Initially queued → 0% (no snapshot fallback)
    assert_eq!(progress.percent, 0);
    assert_eq!(progress.stage.0, "queued");
}
