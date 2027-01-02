//! Smoke test: Job container boots and runs a job under 5 seconds (AES704).

use std::time::Instant;

use psd_job::{JobContainer, JobRequestVO};

#[test]
fn smoke_container_boots_and_runs_job() {
    let started = Instant::now();
    let container = JobContainer::new();
    let fixture = std::path::Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures/fixture-simple.psd")
        .to_string_lossy()
        .into_owned();

    let resp = container
        .orchestrator()
        .execute(
            JobRequestVO::run(fixture)
                .with_transport(Some(psd_shared::EffectcraftTransportConfig::Fake)),
        )
        .expect("smoke run job");

    let elapsed = started.elapsed();
    assert!(matches!(resp, psd_job::JobResponseVO::RunCreated(_)));
    assert!(
        elapsed.as_secs_f64() < 5.0,
        "boot+run took {:.2}s",
        elapsed.as_secs_f64()
    );
}
