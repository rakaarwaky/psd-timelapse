//! Acceptance test: job run returns a valid queued job record (AES704).

use psd_job::{
    CapabilitiesJobRun, JobConfigVO, JobRegistry, JobRequestVO,
    contract_job_protocol::IJobRunProtocol,
};
use std::path::Path;

#[test]
fn acceptance_job_run_returns_queued_record_for_existing_file() {
    let registry = JobRegistry::new();
    let path = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    let request = JobRequestVO::run(path.to_string_lossy().into_owned());
    let run = CapabilitiesJobRun::new()
        .run_job(&registry, &request, &JobConfigVO::default())
        .expect("job run succeeds");
    assert_eq!(run.status, psd_job::JobStatusVO::Queued);
    assert!(!run.job_id.to_string().is_empty());
    assert!(run.input_path.0.contains("fixture-simple"));
    assert!(run.output_path.0.ends_with(".mp4"));
}
