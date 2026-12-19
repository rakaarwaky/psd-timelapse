use psd_job::{
    CapabilitiesJobStatus, JobId, JobProgressVO, JobRegistry, JobRunVO, JobStatusVO,
    contract_job_protocol::IJobStatusProtocol,
};

/// Helper: build a `JobRunVO` with a snapshot progress, clearing it when `None`.
fn make_run(job_id: JobId, status: JobStatusVO, snapshot: Option<JobProgressVO>) -> JobRunVO {
    let placeholder = JobProgressVO::new(job_id, "queued", 0, "job queued");
    let mut run = JobRunVO::new(
        job_id,
        status,
        "input.psd",
        "/tmp/output/input.mp4",
        placeholder,
    );
    run.progress = snapshot;
    run
}

#[test]
fn status_reports_snapshot_percent_when_progress_is_some() {
    let job_id = JobId::generate();
    let snapshot = JobProgressVO::new(job_id, "rendering", 42, "frame 42/100");
    let run = make_run(job_id, JobStatusVO::Running, Some(snapshot));
    let registry = JobRegistry::from_records(vec![run]);

    let progress = CapabilitiesJobStatus::new()
        .status(&registry, job_id)
        .unwrap();

    assert_eq!(progress.percent, 42);
}

#[test]
fn status_falls_back_to_100_when_no_snapshot_and_completed() {
    let job_id = JobId::generate();
    let run = make_run(job_id, JobStatusVO::Completed, None);
    let registry = JobRegistry::from_records(vec![run]);

    let progress = CapabilitiesJobStatus::new()
        .status(&registry, job_id)
        .unwrap();

    assert_eq!(progress.percent, 100);
}

#[test]
fn status_falls_back_to_0_when_no_snapshot_and_queued() {
    let job_id = JobId::generate();
    let run = make_run(job_id, JobStatusVO::Queued, None);
    let registry = JobRegistry::from_records(vec![run]);

    let progress = CapabilitiesJobStatus::new()
        .status(&registry, job_id)
        .unwrap();

    assert_eq!(progress.percent, 0);
}

#[test]
fn status_falls_back_to_0_when_no_snapshot_and_failed() {
    let job_id = JobId::generate();
    let run = make_run(job_id, JobStatusVO::Failed, None);
    let registry = JobRegistry::from_records(vec![run]);

    let progress = CapabilitiesJobStatus::new()
        .status(&registry, job_id)
        .unwrap();

    assert_eq!(progress.percent, 0);
}
