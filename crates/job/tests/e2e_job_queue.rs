//! End-to-end test: queue, status, list, and cancel via the public API (AES704).

use psd_job::{
    CapabilitiesJobCancel, CapabilitiesJobRun, CapabilitiesJobStatus, JobConfigVO, JobRegistry,
    JobRequestVO, JobStatusVO,
    contract_job_protocol::{IJobCancelProtocol, IJobRunProtocol, IJobStatusProtocol},
};

#[test]
fn e2e_job_queue_flow() {
    let registry = JobRegistry::new();
    let config = JobConfigVO::default();

    let tmp_dir = tempfile::TempDir::new().expect("temp dir");
    let input_path = tmp_dir.path().join("e2e.psd");
    std::fs::write(&input_path, b"fake psd").expect("write PSD");

    // 1. Queue job
    let run = CapabilitiesJobRun::new()
        .run_job(
            &registry,
            &JobRequestVO::run(input_path.to_string_lossy().into_owned()),
            &config,
        )
        .expect("queue job");
    assert_eq!(run.status, JobStatusVO::Queued);

    // 2. Check status
    let progress = CapabilitiesJobStatus::new()
        .status(&registry, run.job_id)
        .expect("status");
    assert_eq!(progress.job_id, run.job_id);
    assert_eq!(progress.stage.0, "queued");

    // 3. List jobs
    let items = registry.list_items();
    assert!(items.iter().any(|i| i.job_id == run.job_id));

    // 4. Cancel job
    let canceled = CapabilitiesJobCancel::new()
        .cancel_job(&registry, run.job_id)
        .expect("cancel job");
    assert_eq!(canceled.status, JobStatusVO::Cancelled);
}
