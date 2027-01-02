use psd_job::{
    CapabilitiesJobCancel, CapabilitiesJobStatus, JobId, JobProgressVO, JobRegistry, JobRunVO,
    JobStatusVO,
    contract_job_protocol::{IJobCancelProtocol, IJobStatusProtocol},
    utility_job_persistence as persistence,
};
use tempfile::TempDir;

/// Helper: build a `JobRunVO` with an optional snapshot progress.
fn make_run(job_id: JobId, status: JobStatusVO, snapshot: Option<JobProgressVO>) -> JobRunVO {
    let mut run = JobRunVO::new(
        job_id,
        status,
        "input.psd",
        "/tmp/output/input.mp4",
        JobProgressVO::new(job_id, "queued", 0, "job queued"),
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

    assert_eq!(progress.stage.0, "rendering");
    assert_eq!(progress.percent, 42);
    assert_eq!(progress.message, "frame 42/100");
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

#[test]
fn status_preserves_last_known_percent_for_failed_job_with_snapshot() {
    let job_id = JobId::generate();
    let snapshot = JobProgressVO::new(job_id, "rendering", 65, "rendering mp4 (62/100 frames)");
    let run = make_run(job_id, JobStatusVO::Failed, Some(snapshot));
    let registry = JobRegistry::from_records(vec![run]);

    let progress = CapabilitiesJobStatus::new()
        .status(&registry, job_id)
        .expect("status");

    assert_eq!(progress.stage.0, "failed");
    assert_eq!(progress.percent, 65);
}

#[test]
fn status_reports_cancelled_stage_after_cancel_job() {
    let job_id = JobId::generate();
    let run = make_run(
        job_id,
        JobStatusVO::Queued,
        Some(JobProgressVO::new(job_id, "queued", 0, "job queued")),
    );
    let registry = JobRegistry::from_records(vec![run]);

    CapabilitiesJobCancel::new()
        .cancel_job(&registry, job_id)
        .expect("cancel queued job");

    let progress = CapabilitiesJobStatus::new()
        .status(&registry, job_id)
        .expect("status after cancel");
    assert_eq!(progress.stage.0, "cancelled");
    assert_eq!(progress.percent, 0);
}

#[test]
fn status_overrides_stale_snapshot_stage_for_non_running_status() {
    let job_id = JobId::generate();
    let stale_snapshot = JobProgressVO::new(job_id, "rendering", 42, "frame 42/100");
    let run = make_run(job_id, JobStatusVO::Cancelled, Some(stale_snapshot));
    let registry = JobRegistry::from_records(vec![run]);

    let progress = CapabilitiesJobStatus::new()
        .status(&registry, job_id)
        .expect("status");
    assert_eq!(progress.stage.0, "cancelled");

    // Completed with "rendered" preserves the "rendered" stage label.
    let id_rendered = JobId::generate();
    let rendered_run = make_run(
        id_rendered,
        JobStatusVO::Completed,
        Some(JobProgressVO::new(
            id_rendered,
            "rendered",
            100,
            "render complete",
        )),
    );
    let reg_rendered = JobRegistry::from_records(vec![rendered_run]);
    let prog_rendered = CapabilitiesJobStatus::new()
        .status(&reg_rendered, id_rendered)
        .expect("status rendered");
    assert_eq!(prog_rendered.stage.0, "rendered");

    // Completed with a stale "rendering" snapshot overrides stage to "completed".
    let id_stale = JobId::generate();
    let stale_completed = make_run(
        id_stale,
        JobStatusVO::Completed,
        Some(JobProgressVO::new(id_stale, "rendering", 90, "stale")),
    );
    let reg_stale = JobRegistry::from_records(vec![stale_completed]);
    let prog_stale = CapabilitiesJobStatus::new()
        .status(&reg_stale, id_stale)
        .expect("status stale completed");
    assert_eq!(prog_stale.stage.0, "completed");
}

#[test]
fn persistence_upsert_is_atomic_and_leaves_no_tmp_files() {
    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");

    let id1 = JobId::generate();
    let run1 = make_run(id1, JobStatusVO::Queued, None);

    persistence::upsert_job_record_at_path(&run1, &path).expect("upsert run1");
    let loaded = persistence::load_jobs_from_path(&path);
    assert_eq!(loaded.len(), 1);
    assert_eq!(loaded[0].job_id, id1);

    // Overwrite cleanly and verify no leftover `.tmp.*` files remain.
    let mut run1_done = run1;
    run1_done.status = JobStatusVO::Completed;
    persistence::upsert_job_record_at_path(&run1_done, &path).expect("upsert run1_done");
    let loaded2 = persistence::load_jobs_from_path(&path);
    assert_eq!(loaded2.len(), 1);
    assert_eq!(loaded2[0].status, JobStatusVO::Completed);

    let leftovers: Vec<_> = std::fs::read_dir(tmp.path())
        .expect("read dir")
        .filter_map(Result::ok)
        .filter(|e| e.file_name().to_string_lossy().contains(".tmp."))
        .collect();
    assert!(leftovers.is_empty(), "leftover tmp files: {leftovers:?}");
}

#[test]
fn persistence_upsert_preserves_concurrent_job_records() {
    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");

    let id1 = JobId::generate();
    let id2 = JobId::generate();
    let run1 = make_run(id1, JobStatusVO::Queued, None);
    let run2 = make_run(id2, JobStatusVO::Queued, None);

    persistence::upsert_job_record_at_path(&run1, &path).expect("upsert run1");
    persistence::upsert_job_record_at_path(&run2, &path).expect("upsert run2");

    let mut run1_updated = run1;
    run1_updated.status = JobStatusVO::Running;
    persistence::upsert_job_record_at_path(&run1_updated, &path).expect("upsert run1_updated");

    let loaded = persistence::load_jobs_from_path(&path);
    assert_eq!(loaded.len(), 2);
    assert!(
        loaded
            .iter()
            .any(|r| r.job_id == id1 && r.status == JobStatusVO::Running)
    );
    assert!(
        loaded
            .iter()
            .any(|r| r.job_id == id2 && r.status == JobStatusVO::Queued)
    );
}

/// True parallel upserts: two threads hammer the same ledger with distinct
/// records; the advisory lock must preserve every record (BE-S5-001).
#[test]
fn persistence_parallel_upserts_from_two_threads_lose_no_records() {
    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");

    let ids_a: Vec<JobId> = (0..8).map(|_| JobId::generate()).collect();
    let ids_b: Vec<JobId> = (0..8).map(|_| JobId::generate()).collect();
    let runs_a: Vec<JobRunVO> = ids_a
        .iter()
        .map(|id| make_run(*id, JobStatusVO::Queued, None))
        .collect();
    let runs_b: Vec<JobRunVO> = ids_b
        .iter()
        .map(|id| make_run(*id, JobStatusVO::Queued, None))
        .collect();

    let path_a = path.clone();
    let path_b = path.clone();
    let handle_a = std::thread::spawn(move || {
        for run in &runs_a {
            persistence::upsert_job_record_at_path(run, &path_a).expect("upsert a");
        }
    });
    let handle_b = std::thread::spawn(move || {
        for run in &runs_b {
            persistence::upsert_job_record_at_path(run, &path_b).expect("upsert b");
        }
    });
    handle_a.join().expect("thread a");
    handle_b.join().expect("thread b");

    let loaded = persistence::load_jobs_from_path(&path);
    assert_eq!(loaded.len(), 16, "no records may be lost: {loaded:?}");
    for id in ids_a.iter().chain(ids_b.iter()) {
        assert!(loaded.iter().any(|r| r.job_id == *id), "missing {id}");
    }
}
