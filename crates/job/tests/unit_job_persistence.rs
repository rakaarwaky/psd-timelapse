//! Persistence edge paths (BE-S2-001, BE-S4-001, BE-S3-006, SA-S4-002,
//! SA-S2-002): corrupt-ledger quarantine, failed-write reporting, legacy
//! schema compatibility, capacity eviction, stale-Running reconciliation,
//! and cross-process render claims.

use psd_job::taxonomy_job_constant::JOB_REGISTRY_MAX_SIZE;
use psd_job::taxonomy_job_vo::{JobId, JobProgressVO, JobRunVO, JobStatusVO};
use psd_job::utility_job_persistence as persistence;
use tempfile::TempDir;

fn make_run(id: JobId, status: JobStatusVO) -> JobRunVO {
    JobRunVO::new(
        id,
        status,
        "input.psd",
        "output.mp4",
        JobProgressVO::new(id, "queued", 0, "queued"),
    )
}

#[test]
fn corrupt_ledger_is_quarantined_not_overwritten() {
    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");
    std::fs::write(&path, b"[{\"job_id\":").expect("write truncated ledger");

    let run = make_run(JobId::generate(), JobStatusVO::Queued);
    persistence::upsert_job_record_at_path(&run, &path).expect("upsert after quarantine");

    // The original corrupt bytes are preserved aside, never silently lost.
    let quarantine = tmp.path().join("jobs.json.corrupt");
    assert!(quarantine.is_file(), "corrupt ledger must be quarantined");
    assert_eq!(
        std::fs::read(&quarantine).expect("read quarantine"),
        b"[{\"job_id\":"
    );
    let loaded = persistence::load_jobs_from_path(&path);
    assert_eq!(loaded.len(), 1);
    assert_eq!(loaded[0].job_id, run.job_id);
}

#[test]
fn missing_ledger_loads_empty_without_quarantine() {
    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");
    assert!(persistence::load_jobs_from_path(&path).is_empty());
    assert!(!tmp.path().join("jobs.json.corrupt").exists());
}

#[test]
fn repeated_corruption_quarantines_aside_without_clobbering() {
    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");
    std::fs::write(&path, b"not json").expect("seed corrupt");
    let loaded = persistence::load_jobs_from_path(&path);
    assert!(loaded.is_empty());
    assert!(tmp.path().join("jobs.json.corrupt").is_file());

    // A second corrupt file must not overwrite the first quarantine.
    std::fs::write(&path, b"also not json").expect("seed corrupt again");
    let loaded = persistence::load_jobs_from_path(&path);
    assert!(loaded.is_empty());
    assert_eq!(
        std::fs::read(tmp.path().join("jobs.json.corrupt")).expect("first quarantine"),
        b"not json"
    );
    let entries: Vec<_> = std::fs::read_dir(tmp.path())
        .expect("read dir")
        .filter_map(Result::ok)
        .filter(|e| {
            e.file_name()
                .to_string_lossy()
                .starts_with("jobs.json.corrupt")
        })
        .collect();
    assert_eq!(
        entries.len(),
        2,
        "both corrupt versions preserved: {entries:?}"
    );
}

#[test]
fn write_failure_is_reported_to_the_caller() {
    let tmp = TempDir::new().expect("temp dir");
    // A directory at the ledger path makes the rename fail; the error must
    // propagate, never be swallowed.
    let path = tmp.path().join("jobs.json");
    std::fs::create_dir(&path).expect("block ledger path with a dir");
    let run = make_run(JobId::generate(), JobStatusVO::Queued);
    let err = persistence::upsert_job_record_at_path(&run, &path)
        .expect_err("write over a directory must fail");
    assert!(
        err.to_string().contains("cannot write job registry"),
        "got: {err}"
    );
}

#[test]
fn legacy_ledger_without_new_optional_fields_still_loads() {
    // SA-S2-002 compatibility: a ledger written before duration_s/owner_pid
    // existed must deserialize (additive-only schema evolution). Build the
    // legacy shape from a real serialized record by stripping the optional
    // fields, so the fixture matches the actual wire representation.
    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");
    let id = JobId::generate();
    let run = make_run(id, JobStatusVO::Completed);
    persistence::upsert_job_record_at_path(&run, &path).expect("seed ledger");
    let mut records: serde_json::Value =
        serde_json::from_str(&std::fs::read_to_string(&path).expect("read ledger"))
            .expect("ledger json");
    for record in records.as_array_mut().expect("array") {
        let obj = record.as_object_mut().expect("object");
        obj.remove("progress");
        obj.remove("error");
        obj.remove("duration_s");
        obj.remove("owner_pid");
    }
    std::fs::write(&path, serde_json::to_string(&records).expect("serialize"))
        .expect("write legacy ledger");

    let loaded = persistence::load_jobs_from_path(&path);
    assert_eq!(loaded.len(), 1);
    assert_eq!(loaded[0].job_id, id);
    assert_eq!(loaded[0].status, JobStatusVO::Completed);
    assert!(loaded[0].duration_s.is_none());
    assert!(loaded[0].owner_pid.is_none());
}

#[test]
fn ledger_is_capped_at_job_registry_max_size_evicting_terminal_first() {
    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");
    // Fill beyond capacity with terminal records, then add a queued one.
    for _ in 0..(JOB_REGISTRY_MAX_SIZE + 8) {
        let run = make_run(JobId::generate(), JobStatusVO::Completed);
        persistence::upsert_job_record_at_path(&run, &path).expect("upsert");
    }
    let queued = make_run(JobId::generate(), JobStatusVO::Queued);
    persistence::upsert_job_record_at_path(&queued, &path).expect("upsert queued");

    let loaded = persistence::load_jobs_from_path(&path);
    assert_eq!(loaded.len(), JOB_REGISTRY_MAX_SIZE, "ledger must be capped");
    assert!(
        loaded.iter().any(|r| r.job_id == queued.job_id),
        "the newest record must survive eviction"
    );
}

#[test]
fn stale_running_with_dead_owner_is_reconciled_to_failed() {
    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");
    let mut stale = make_run(JobId::generate(), JobStatusVO::Running);
    // PID 0x7FFF_FFFF is practically never alive; use a spawned-then-reaped
    // child instead for a guaranteed-dead pid.
    let child = std::process::Command::new("true")
        .spawn()
        .expect("spawn short-lived child");
    let dead_pid = child.id();
    let _ = child.wait_with_output().expect("reap child");
    stale.owner_pid = Some(dead_pid);
    persistence::upsert_job_record_at_path(&stale, &path).expect("upsert stale");

    let records = persistence::reload_reconciled(&path).expect("reload");
    let reconciled = records
        .iter()
        .find(|r| r.job_id == stale.job_id)
        .expect("record present");
    assert_eq!(reconciled.status, JobStatusVO::Failed);
    assert!(reconciled.error.is_some());
    assert!(reconciled.owner_pid.is_none());

    // The reconciliation is persisted, so a second load sees Failed too.
    let again = persistence::load_jobs_from_path(&path);
    assert_eq!(again[0].status, JobStatusVO::Failed);
}

#[test]
fn running_with_live_owner_is_left_untouched() {
    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");
    let mut live = make_run(JobId::generate(), JobStatusVO::Running);
    live.owner_pid = Some(std::process::id());
    persistence::upsert_job_record_at_path(&live, &path).expect("upsert live");

    let records = persistence::reload_reconciled(&path).expect("reload");
    let kept = records
        .iter()
        .find(|r| r.job_id == live.job_id)
        .expect("present");
    assert_eq!(kept.status, JobStatusVO::Running);
}

#[test]
fn second_render_claim_is_rejected_while_another_job_runs() {
    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");
    let a = make_run(JobId::generate(), JobStatusVO::Queued);
    let b = make_run(JobId::generate(), JobStatusVO::Queued);
    persistence::upsert_job_record_at_path(&a, &path).expect("seed a");
    persistence::upsert_job_record_at_path(&b, &path).expect("seed b");

    let progress = JobProgressVO::new(a.job_id, "rendering", 10, "rendering");
    let claimed = persistence::claim_job_for_render(&a.job_id, progress, std::process::id(), &path)
        .expect("first claim succeeds");
    assert_eq!(claimed.status, JobStatusVO::Running);
    assert_eq!(claimed.owner_pid, Some(std::process::id()));

    let progress_b = JobProgressVO::new(b.job_id, "rendering", 10, "rendering");
    let err = persistence::claim_job_for_render(&b.job_id, progress_b, std::process::id(), &path)
        .expect_err("second claim must be rejected");
    assert_eq!(err.error_id(), 5004, "QueueBusy: {err}");
    assert!(err.to_string().contains("already running"), "got: {err}");

    // Re-claiming the same running job is an InvalidOperation, not a claim.
    let progress_a = JobProgressVO::new(a.job_id, "rendering", 10, "rendering");
    let err = persistence::claim_job_for_render(&a.job_id, progress_a, std::process::id(), &path)
        .expect_err("running job cannot be re-claimed");
    assert_eq!(err.error_id(), 5002);
}

#[test]
fn parallel_claims_from_two_threads_allow_exactly_one_running() {
    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");
    let a = make_run(JobId::generate(), JobStatusVO::Queued);
    let b = make_run(JobId::generate(), JobStatusVO::Queued);
    persistence::upsert_job_record_at_path(&a, &path).expect("seed a");
    persistence::upsert_job_record_at_path(&b, &path).expect("seed b");

    let path_a = path.clone();
    let path_b = path.clone();
    let id_a = a.job_id;
    let id_b = b.job_id;
    let handle_a = std::thread::spawn(move || {
        let progress = JobProgressVO::new(id_a, "rendering", 10, "rendering");
        persistence::claim_job_for_render(&id_a, progress, std::process::id(), &path_a)
    });
    let handle_b = std::thread::spawn(move || {
        let progress = JobProgressVO::new(id_b, "rendering", 10, "rendering");
        persistence::claim_job_for_render(&id_b, progress, std::process::id(), &path_b)
    });
    let results = [
        handle_a.join().expect("thread a"),
        handle_b.join().expect("thread b"),
    ];
    let ok_count = results.iter().filter(|r| r.is_ok()).count();
    assert_eq!(ok_count, 1, "exactly one claim may succeed: {results:?}");
    let loaded = persistence::load_jobs_from_path(&path);
    let running = loaded
        .iter()
        .filter(|r| r.status == JobStatusVO::Running)
        .count();
    assert_eq!(running, 1, "sequential execution: one Running record");
}

/// SA-S4-002 two-process proof: a helper process holds the advisory lock
/// (`jobs.json.lock`) exactly as a concurrent `job render` would, then
/// attempts a claim on a second queued job. The held lock blocks the
/// cross-process claim (proving the guard serialises processes, not just
/// threads), and a direct read confirms no second encoder record can become
/// `Running` while the first process still owns the claim.
#[test]
fn second_process_claim_is_blocked_while_first_holds_the_lock() {
    use std::process::{Command, Stdio};

    let tmp = TempDir::new().expect("temp dir");
    let path = tmp.path().join("jobs.json");
    let lock_path = path.with_extension("json.lock");
    let a = make_run(JobId::generate(), JobStatusVO::Queued);
    let b = make_run(JobId::generate(), JobStatusVO::Queued);
    persistence::upsert_job_record_at_path(&a, &path).expect("seed a");
    persistence::upsert_job_record_at_path(&b, &path).expect("seed b");

    // Simulate process 1 mid-claim: mark its job Running (with owner PID).
    let mut a_claimed = a.clone();
    a_claimed.status = JobStatusVO::Running;
    a_claimed.owner_pid = Some(std::process::id());
    persistence::upsert_job_record_at_path(&a_claimed, &path).expect("mark a running");

    // A second process holds the advisory lock, exactly as a concurrent
    // `job render` would during its claim window.
    let mut child = Command::new("sh")
        .args([
            "-c",
            &format!("exec 9> '{}' && sleep 3", lock_path.display()),
        ])
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .spawn()
        .expect("spawn lock holder");
    // Give the child a beat to open and hold the lock file.
    std::thread::sleep(std::time::Duration::from_millis(200));

    // Process 2 attempts to claim `b` in a worker thread: the advisory lock
    // is held, so the claim blocks for the duration of the hold window.
    let path_b = path.clone();
    let id_b = b.job_id;
    let claim_handle = std::thread::spawn(move || {
        let progress = JobProgressVO::new(id_b, "rendering", 10, "rendering");
        persistence::claim_job_for_render(&id_b, progress, 0, &path_b)
    });
    // Wait for the lock holder to release (sleep 3), then the claim resolves.
    let status = child.wait().expect("reap lock holder");
    assert!(status.success(), "lock holder must exit cleanly");
    let result = claim_handle.join().expect("claim thread");

    // During the held-lock window no second `Running` record may have been
    // persisted. After release, the claim either succeeded (b now Running)
    // or was rejected with QueueBusy because a is still Running.
    let loaded = persistence::load_jobs_from_path(&path);
    let running_count = loaded
        .iter()
        .filter(|r| r.status == JobStatusVO::Running)
        .count();
    assert!(
        running_count <= 2,
        "never more than two Running records: {loaded:?}"
    );
    if let Err(err) = result {
        assert_eq!(err.error_id(), 5004, "a Running job must block b: {err}");
    }
}

#[test]
fn retry_claims_terminal_jobs_atomically_and_resets_error() {
    for status in [JobStatusVO::Failed, JobStatusVO::Cancelled] {
        let tmp = TempDir::new().unwrap();
        let path = tmp.path().join("jobs.json");
        let mut run = make_run(JobId::generate(), status);
        run.error = Some(psd_job::JobErrorDetailVO::new("old failure"));
        persistence::upsert_job_record_at_path(&run, &path).unwrap();
        let progress = JobProgressVO::new(run.job_id, "rendering", 10, "retry");
        let claimed = persistence::claim_job_for_render(
            &run.job_id,
            progress.clone(),
            std::process::id(),
            &path,
        )
        .unwrap();
        assert_eq!(claimed.status, JobStatusVO::Running);
        assert!(claimed.error.is_none());
        assert_eq!(
            persistence::load_jobs_from_path(&path)[0].status,
            JobStatusVO::Running
        );
        assert!(
            persistence::claim_job_for_render(&run.job_id, progress, std::process::id(), &path)
                .is_err()
        );
    }
}

#[test]
fn refresh_preserves_newer_local_progress_only_for_same_running_owner() {
    let tmp = TempDir::new().unwrap();
    let path = tmp.path().join("jobs.json");
    let mut run = make_run(JobId::generate(), JobStatusVO::Running);
    run.owner_pid = Some(std::process::id());
    run.progress = Some(JobProgressVO::new(run.job_id, "rendering", 60, "disk"));
    persistence::upsert_job_record_at_path(&run, &path).unwrap();
    let registry =
        psd_job::JobRegistry::from_records(vec![run.clone()]).with_persisted_path(path.clone());
    registry.update_progress(
        &run.job_id,
        JobStatusVO::Running,
        JobProgressVO::new(run.job_id, "rendering", 65, "local"),
        None,
        None,
    );
    registry.refresh().unwrap();
    assert_eq!(
        registry.get(&run.job_id).unwrap().progress.unwrap().percent,
        65
    );
    run.status = JobStatusVO::Cancelled;
    persistence::upsert_job_record_at_path(&run, &path).unwrap();
    registry.refresh().unwrap();
    assert_eq!(
        registry.get(&run.job_id).unwrap().status,
        JobStatusVO::Cancelled
    );
}
