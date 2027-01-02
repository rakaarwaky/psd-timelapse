//! Contract test: job protocol seams adhere to expected behavior (AES704).

use psd_job::{
    CapabilitiesJobCancel, CapabilitiesJobList, CapabilitiesJobRender, CapabilitiesJobRun,
    CapabilitiesJobStatus, JobConfigVO, JobId, JobRegistry, JobRequestVO, JobStatusVO,
    contract_job_protocol::{
        IJobCancelProtocol, IJobListProtocol, IJobRenderProtocol, IJobRunProtocol,
        IJobStatusProtocol,
    },
};

#[test]
fn contract_run_protocol_rejects_non_run_operation() {
    let run_cap = CapabilitiesJobRun::new();
    let registry = JobRegistry::new();
    let config = JobConfigVO::default();
    let request = JobRequestVO {
        operation: psd_job::taxonomy_job_vo::JobOperationVO::List,
        input_path: None,
        job_id: None,
        render_format: None,
        frame: None,
        transport: None,
    };
    let err = run_cap.run_job(&registry, &request, &config).unwrap_err();
    assert!(
        err.to_string()
            .contains("run_job requires JobOperationVO::Run")
    );
}

#[test]
fn contract_render_protocol_rejects_unknown_job() {
    let render_cap = CapabilitiesJobRender::new();
    let registry = JobRegistry::new();
    let err = render_cap
        .render_job(&registry, JobId::generate(), None, None)
        .unwrap_err();
    assert!(err.to_string().contains("not found"));
}

#[test]
fn contract_render_protocol_rejects_non_queued_state() {
    let registry = JobRegistry::new();
    let run_cap = CapabilitiesJobRun::new();
    let tmp_dir = tempfile::TempDir::new().expect("temp dir");
    let input_path = tmp_dir.path().join("render-contract.psd");
    std::fs::write(&input_path, b"psd").expect("write PSD");

    let config = JobConfigVO {
        output_dir: Some(tmp_dir.path().to_string_lossy().into_owned()),
        ..Default::default()
    };
    let request = JobRequestVO::run(input_path.to_string_lossy().into_owned());
    let run = run_cap
        .run_job(&registry, &request, &config)
        .expect("run job");

    registry.update_status(&run.job_id, JobStatusVO::Completed);

    let render_cap = CapabilitiesJobRender::new();
    let err = render_cap
        .render_job(&registry, run.job_id, None, None)
        .unwrap_err();
    assert!(
        err.to_string()
            .contains("requires a queued, failed, or cancelled job"),
        "got: {err}"
    );
}

#[test]
fn contract_list_protocol_returns_empty_for_new_registry() {
    let list_cap = CapabilitiesJobList::new();
    let registry = JobRegistry::new();
    let items = list_cap.list_jobs(&registry).expect("list jobs");
    assert!(items.is_empty());
}

#[test]
fn contract_status_protocol_reports_not_found_for_unknown_id() {
    let status_cap = CapabilitiesJobStatus::new();
    let registry = JobRegistry::new();
    let job_id = psd_job::taxonomy_job_vo::JobId::generate();
    let err = status_cap.status(&registry, job_id).unwrap_err();
    // Stable codes, not messages (SA-S3-003).
    assert_eq!(err.error_id(), 5001);
    assert_eq!(err.error_code(), "JOB_NOT_FOUND");
}

#[test]
fn contract_cancel_protocol_rejects_unknown_job() {
    let cancel_cap = CapabilitiesJobCancel::new();
    let registry = JobRegistry::new();
    let job_id = psd_job::taxonomy_job_vo::JobId::generate();
    let err = cancel_cap.cancel_job(&registry, job_id).unwrap_err();
    assert_eq!(err.error_id(), 5001);
    assert_eq!(err.error_code(), "JOB_NOT_FOUND");
}

#[test]
fn contract_cancel_protocol_rejects_terminal_state() {
    let registry = JobRegistry::new();
    let run_cap = CapabilitiesJobRun::new();
    let config = JobConfigVO::default();
    let tmp_dir = tempfile::TempDir::new().expect("temp dir");
    let input_path = tmp_dir.path().join("cancel.psd");
    std::fs::write(&input_path, b"psd").expect("write PSD");

    let request = JobRequestVO::run(input_path.to_string_lossy().into_owned());
    let run = run_cap
        .run_job(&registry, &request, &config)
        .expect("run job");

    // Mark completed
    registry.update_status(&run.job_id, JobStatusVO::Completed);

    let cancel_cap = CapabilitiesJobCancel::new();
    let err = cancel_cap.cancel_job(&registry, run.job_id).unwrap_err();
    assert_eq!(err.error_id(), 5003);
    assert_eq!(err.error_code(), "JOB_TERMINAL_STATE");
}

#[test]
fn contract_job_error_display_is_not_double_wrapped() {
    // SA-S3-004: constructors store bare operands; Display supplies the sentence.
    let err = psd_job::JobError::not_found("abc");
    assert_eq!(err.to_string(), "job 'abc' not found");
    let err = psd_job::JobError::terminal_state("abc", "completed");
    assert_eq!(
        err.to_string(),
        "job 'abc' is in terminal state 'completed'"
    );
}
