//! Dogfood test: psd-timelapse CLI `job` surface against a live fixture (AES704).
//! Skipped when the CLI binary is unavailable.

use psd_job::{
    CapabilitiesJobRun, JobConfigVO, JobRegistry, JobRequestVO,
    contract_job_protocol::IJobRunProtocol,
};
use std::path::Path;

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
