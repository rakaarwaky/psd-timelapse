//! Integration tests for `JobContainer`, `JobOrchestrator`, and capability DI wiring (AES704).

use std::path::Path;
use std::sync::Arc;

use psd_job::{
    CapabilitiesJobCancel, CapabilitiesJobList, CapabilitiesJobRun, CapabilitiesJobStatus,
    JobConfigVO, JobContainer, JobRegistry, JobRequestVO, JobStatusVO,
    contract_job_aggregate::IJobAggregate,
    contract_job_protocol::{
        IJobCancelProtocol, IJobListProtocol, IJobRunProtocol, IJobStatusProtocol,
    },
};

fn fixture_path() -> String {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures/fixture-simple.psd")
        .to_string_lossy()
        .into_owned()
}

#[test]
fn integration_container_wires_all_capabilities_into_aggregate() {
    let container = JobContainer::new();
    let orchestrator = container.orchestrator();
    // The container must construct without panicking; exercising default
    // capability wiring is the integration test.
    let _: Arc<dyn IJobAggregate> = orchestrator;
}

#[test]
fn integration_run_capability_persists_job_to_registry() {
    let registry = JobRegistry::new();
    let config = JobConfigVO::default();
    let run = CapabilitiesJobRun::new()
        .run_job(&registry, &JobRequestVO::run(fixture_path()), &config)
        .expect("run job");
    let snapshot = registry.snapshot();
    assert_eq!(snapshot.len(), 1);
    assert_eq!(snapshot[0].job_id, run.job_id);
}

#[test]
fn integration_list_capability_returns_snapshot_items() {
    let registry = JobRegistry::new();
    let items = CapabilitiesJobList::new()
        .list_jobs(&registry)
        .expect("list jobs");
    assert!(items.is_empty());
}

#[test]
fn integration_status_capability_queries_registry_entry() {
    let registry = JobRegistry::new();
    let config = JobConfigVO::default();
    let run = CapabilitiesJobRun::new()
        .run_job(&registry, &JobRequestVO::run(fixture_path()), &config)
        .expect("run job");
    let progress = CapabilitiesJobStatus::new()
        .status(&registry, run.job_id)
        .expect("status job");
    assert_eq!(progress.job_id, run.job_id);
    assert_eq!(progress.percent, 0);
}

#[test]
fn integration_cancel_capability_updates_status_in_registry() {
    let registry = JobRegistry::new();
    let config = JobConfigVO::default();
    let run = CapabilitiesJobRun::new()
        .run_job(&registry, &JobRequestVO::run(fixture_path()), &config)
        .expect("run job");
    let cancelled = CapabilitiesJobCancel::new()
        .cancel_job(&registry, run.job_id)
        .expect("cancel job");
    assert_eq!(cancelled.status, JobStatusVO::Cancelled);
    // Registry reflects the cancellation
    let items = CapabilitiesJobList::new()
        .list_jobs(&registry)
        .expect("list after cancel");
    assert_eq!(items[0].status, JobStatusVO::Cancelled);
}
