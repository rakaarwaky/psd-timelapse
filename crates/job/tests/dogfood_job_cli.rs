//! Dogfood test: drive the Job aggregate through a real CLI round trip (AES704).

use psd_job::{
    CapabilitiesJobRun, JobConfigVO, JobListItemVO, JobRegistry, JobRequestVO, JobStatusVO,
    contract_job_protocol::IJobRunProtocol,
};
use std::path::Path;

#[test]
fn dogfood_run_then_list_includes_new_job() {
    let registry = JobRegistry::new();
    let config = JobConfigVO::default();

    // Create a temp PSD fixture
    let tmp_dir = tempfile::TempDir::new().expect("temp dir");
    let input_path = tmp_dir.path().join("dogfood.psd");
    std::fs::write(&input_path, b"fake psd").expect("write PSD");

    // Queue a job
    let request = JobRequestVO::run(input_path.to_string_lossy().into_owned());
    let run = CapabilitiesJobRun::new()
        .run_job(&registry, &request, &config)
        .expect("run job");
    assert_eq!(run.status, JobStatusVO::Queued);

    // List jobs: the new job should appear
    let items: Vec<_> = registry
        .list_items()
        .into_iter()
        .filter(|item| item.job_id == run.job_id)
        .collect();
    assert_eq!(items.len(), 1);
    let job: &JobListItemVO = &items[0];
    assert_eq!(job.status, JobStatusVO::Queued);
    assert_eq!(job.input_path.0, input_path.to_string_lossy());
}

#[test]
fn dogfood_job_run_against_live_fixture() {
    let registry = JobRegistry::new();
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    let request = JobRequestVO::run(path.to_string_lossy().into_owned());
    let run = CapabilitiesJobRun::new()
        .run_job(&registry, &request, &JobConfigVO::default())
        .expect("dogfood: job run succeeds against fixture");
    assert_eq!(run.status, psd_job::JobStatusVO::Queued);
    assert!(!run.job_id.to_string().is_empty());
}
