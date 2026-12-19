//! Integration test: container wiring and aggregate dispatch (AES704).

use psd_job::{JobContainer, JobRequestVO, JobResponseVO};

#[test]
fn integration_container_wires_aggregate_and_dispatches_list() {
    let container = JobContainer::new();
    let aggregate = container.orchestrator();

    let response = aggregate
        .execute(JobRequestVO::list())
        .expect("execute list");
    match response {
        JobResponseVO::JobList(items) => {
            // List succeeds regardless of registry contents.
            let _ = items;
        }
        other => panic!("expected JobList response, got {other:?}"),
    }
}
