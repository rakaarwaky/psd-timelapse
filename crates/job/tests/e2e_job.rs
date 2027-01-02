//! End-to-end tests: full job request lifecycle through the aggregate (AES704).

use std::path::Path;

use psd_job::{JobContainer, JobOperationVO, JobRequestVO, JobResponseVO, JobStatusVO};
use psd_shared::EffectcraftTransportConfig;

fn fixture_path() -> String {
    Path::new(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures/fixture-simple.psd")
        .to_string_lossy()
        .into_owned()
}

#[test]
fn e2e_run_then_list_reports_the_queued_job() {
    let container = JobContainer::new();
    let orchestrator = container.orchestrator();

    let run_resp = orchestrator
        .execute(
            JobRequestVO::run(fixture_path())
                .with_transport(Some(EffectcraftTransportConfig::Fake)),
        )
        .expect("run job");
    let run = match run_resp {
        JobResponseVO::RunCreated(run) => run,
        other => panic!("expected RunCreated, got {other:?}"),
    };
    assert_eq!(run.status, JobStatusVO::Queued);

    let list_resp = orchestrator
        .execute(JobRequestVO::list())
        .expect("list jobs");
    let items = match list_resp {
        JobResponseVO::JobList(items) => items,
        other => panic!("expected JobList, got {other:?}"),
    };
    assert!(items.iter().any(|item| item.job_id == run.job_id));
}

#[test]
fn e2e_status_and_cancel_round_trip() {
    let container = JobContainer::new();
    let orchestrator = container.orchestrator();
    let run_resp = orchestrator
        .execute(
            JobRequestVO::run(fixture_path())
                .with_transport(Some(EffectcraftTransportConfig::Fake)),
        )
        .expect("run job");
    let job_id = match run_resp {
        JobResponseVO::RunCreated(run) => run.job_id,
        other => panic!("expected RunCreated, got {other:?}"),
    };

    let status_resp = orchestrator
        .execute(JobRequestVO::status(job_id))
        .expect("status job");
    assert!(matches!(status_resp, JobResponseVO::JobStatus(_)));

    let cancel_resp = orchestrator
        .execute(JobRequestVO::cancel(job_id))
        .expect("cancel job");
    let cancelled = match cancel_resp {
        JobResponseVO::Cancelled(item) => item,
        other => panic!("expected Cancelled, got {other:?}"),
    };
    assert_eq!(cancelled.status, JobStatusVO::Cancelled);
}

#[test]
fn e2e_unknown_operation_payload_is_rejected() {
    let container = JobContainer::new();
    let err = container
        .orchestrator()
        .execute(JobRequestVO {
            operation: JobOperationVO::Status,
            input_path: None,
            job_id: None,
            render_format: None,
            frame: None,
            transport: None,
        })
        .expect_err("status without job_id must fail");
    assert!(err.to_string().contains("job_id"));
}
