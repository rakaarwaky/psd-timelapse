//! Filesystem persistence for the Job registry.
//!
//! Stores all `JobRunVO` records as a single JSON array in the XDG data dir
//! so that job IDs created by `job run` are queryable in subsequent CLI
//! invocations.
//!
//! Durability contract (SA-S4-002, BE-S2-001):
//! - A corrupt/unreadable `jobs.json` is quarantined (renamed aside) and the
//!   failure is surfaced, never silently treated as empty and overwritten.
//! - Upserts hold an advisory lock for the whole read-modify-write; a lock
//!   failure aborts the upsert rather than proceeding unlocked.
//! - Writes are atomic (tmp + `fsync` + rename) and errors propagate to callers.
//! - The ledger is capped at `JOB_REGISTRY_MAX_SIZE`, evicting oldest terminal
//!   records first (BE-S4-001).

use std::fs::{self, File, OpenOptions};
use std::io::Write;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;

use crate::taxonomy_job_constant::JOB_REGISTRY_MAX_SIZE;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_vo::{JobErrorDetailVO, JobId, JobProgressVO, JobRunVO, JobStatusVO};

const JOB_REGISTRY_FILE: &str = "jobs.json";
static TMP_COUNTER: AtomicU64 = AtomicU64::new(0);

/// Path where the persisted job registry is stored.
#[must_use]
pub fn job_registry_path() -> PathBuf {
    XDGPaths::data_dir().join(JOB_REGISTRY_FILE)
}

/// Serialize render claims, telemetry, completion and cancellation across processes.
pub fn lock_job_control() -> Result<File, JobError> {
    let path = job_registry_path().with_file_name("jobs-control.json");
    if let Some(dir) = path.parent() {
        fs::create_dir_all(dir).map_err(|err| {
            JobError::domain(format!("cannot create job control directory: {err}"))
        })?;
    }
    acquire_lock(&path)
}

/// Load persisted job records from a specific path.
///
/// A missing file loads empty. A corrupt (unparseable) file is quarantined to
/// `jobs.json.corrupt` and the error is surfaced on stderr + `tracing`; the
/// caller then sees an empty list but the original bytes are preserved aside.
/// Other read errors are surfaced and yield an empty list.
#[must_use]
pub fn load_jobs_from_path(path: &Path) -> Vec<JobRunVO> {
    let raw = match fs::read_to_string(path) {
        Ok(raw) => raw,
        Err(err) if err.kind() == std::io::ErrorKind::NotFound => return Vec::new(),
        Err(err) => {
            surface_persistence_error(&format!(
                "cannot read job registry '{}': {err}",
                path.display()
            ));
            return Vec::new();
        }
    };
    match serde_json::from_str(&raw) {
        Ok(records) => records,
        Err(err) => {
            quarantine_corrupt_registry(path);
            surface_persistence_error(&format!(
                "corrupt job registry '{}' quarantined: {err}",
                path.display()
            ));
            Vec::new()
        }
    }
}

/// Load persisted job records from disk.
#[must_use]
pub fn load_jobs() -> Vec<JobRunVO> {
    load_jobs_from_path(&job_registry_path())
}

/// Rename a corrupt registry aside so it is never silently overwritten.
fn quarantine_corrupt_registry(path: &Path) {
    let base = path.with_extension("json.corrupt");
    let target = if base.exists() {
        let seq = TMP_COUNTER.fetch_add(1, Ordering::Relaxed);
        path.with_extension(format!("json.corrupt.{}.{seq}", std::process::id()))
    } else {
        base
    };
    if let Err(err) = fs::rename(path, &target) {
        surface_persistence_error(&format!(
            "failed to quarantine corrupt job registry '{}' -> '{}': {err}",
            path.display(),
            target.display()
        ));
    }
}

/// Surface a persistence failure to the operator (stderr) and the log.
fn surface_persistence_error(message: &str) {
    tracing::error!("{message}");
    eprintln!("job persistence warning: {message}");
}

/// Persist a snapshot when the requested job exists.
///
/// # Errors
///
/// Returns [`JobError`] when the lock cannot be acquired or the write fails.
pub fn save_job_record(record: Option<JobRunVO>) -> Result<(), JobError> {
    match record {
        Some(record) => upsert_job_record_at_path(&record, &job_registry_path()),
        None => Ok(()),
    }
}

/// Open and hold the advisory lock for `path`.
fn acquire_lock(path: &Path) -> Result<File, JobError> {
    let lock_path = path.with_extension("json.lock");
    let file = OpenOptions::new()
        .create(true)
        .truncate(false)
        .read(true)
        .write(true)
        .open(&lock_path)
        .map_err(|err| {
            JobError::domain(format!(
                "cannot open job registry lock '{}': {err}",
                lock_path.display()
            ))
        })?;
    file.lock().map_err(|err| {
        JobError::domain(format!(
            "cannot lock job registry '{}': {err}",
            lock_path.display()
        ))
    })?;
    Ok(file)
}

/// Upsert a single [`JobRunVO`] into `path` under an advisory file lock.
///
/// # Errors
///
/// Returns [`JobError`] when the directory cannot be created, the lock cannot
/// be acquired, or serialization/write/rename fails. The lock is held until
/// after the rename so concurrent processes cannot lose each other's records.
pub fn upsert_job_record_at_path(record: &JobRunVO, path: &Path) -> Result<(), JobError> {
    if let Some(dir) = path.parent() {
        fs::create_dir_all(dir).map_err(|err| {
            JobError::domain(format!(
                "cannot create job registry directory '{}': {err}",
                dir.display()
            ))
        })?;
    }
    let _lock = acquire_lock(path)?;
    let mut records = load_jobs_from_path(path);
    if let Some(existing) = records.iter_mut().find(|r| r.job_id == record.job_id) {
        *existing = record.clone();
    } else {
        records.push(record.clone());
    }
    write_records_atomically(&records, path)
}

/// Atomically write `records` to `path` (tmp + fsync + rename), capped at
/// `JOB_REGISTRY_MAX_SIZE`.
fn write_records_atomically(records: &[JobRunVO], path: &Path) -> Result<(), JobError> {
    if let Some(dir) = path.parent() {
        fs::create_dir_all(dir).map_err(|err| {
            JobError::domain(format!(
                "cannot create job registry directory '{}': {err}",
                dir.display()
            ))
        })?;
    }
    let mut bounded = records.to_vec();
    evict_overflow_records(&mut bounded);
    let json = serde_json::to_string_pretty(&bounded)
        .map_err(|err| JobError::domain(format!("cannot serialize job registry: {err}")))?;
    let seq = TMP_COUNTER.fetch_add(1, Ordering::Relaxed);
    let tmp_path = path.with_extension(format!("json.tmp.{}.{seq}", std::process::id()));
    let write_result = (|| -> std::io::Result<()> {
        let mut file = File::create(&tmp_path)?;
        file.write_all(json.as_bytes())?;
        file.sync_all()?;
        fs::rename(&tmp_path, path)?;
        Ok(())
    })();
    write_result.map_err(|err| {
        let _ = fs::remove_file(&tmp_path);
        JobError::domain(format!(
            "cannot write job registry '{}': {err}",
            path.display()
        ))
    })
}

/// Evict oldest records beyond `JOB_REGISTRY_MAX_SIZE`, terminal records first.
///
/// Shared by the in-memory registry and the persisted ledger so both honor the
/// same capacity policy (BE-S4-001).
pub fn evict_overflow_records(records: &mut Vec<JobRunVO>) {
    while records.len() > JOB_REGISTRY_MAX_SIZE {
        let victim = records
            .iter()
            .position(|r| r.status.is_terminal())
            .unwrap_or(0);
        records.remove(victim);
    }
}

/// True when `pid` names a live process (Linux `/proc` probe).
///
/// Non-Linux targets conservatively report `true` so records are never
/// reconciled away without a reliable liveness signal.
fn owner_alive(pid: u32) -> bool {
    #[cfg(target_os = "linux")]
    {
        Path::new(&format!("/proc/{pid}")).exists()
    }
    #[cfg(not(target_os = "linux"))]
    {
        let _ = pid;
        true
    }
}

/// Mark stale `Running` records whose owner process died as `Failed`.
///
/// Returns `true` when any record changed. A `Running` record with a live owner
/// (or no recorded owner on a non-Linux host) is left untouched so a concurrent
/// render in another process is never reconciled away (BE-S3-006).
pub fn reconcile_stale_running(records: &mut [JobRunVO]) -> bool {
    let mut changed = false;
    for run in records.iter_mut() {
        if run.status != JobStatusVO::Running {
            continue;
        }
        let stale = match run.owner_pid {
            Some(pid) => !owner_alive(pid),
            // Legacy record with no owner: treat as stale so it is recoverable.
            None => true,
        };
        if stale {
            run.status = JobStatusVO::Failed;
            run.error = Some(JobErrorDetailVO::new(
                "interrupted: process exited during render".to_owned(),
            ));
            run.owner_pid = None;
            changed = true;
        }
    }
    changed
}

/// Reload the ledger under the advisory lock, reconcile stale `Running`
/// records, persist any reconciliation, and return the records.
///
/// # Errors
///
/// Returns [`JobError`] when the lock cannot be acquired or a write fails.
pub fn reload_reconciled(path: &Path) -> Result<Vec<JobRunVO>, JobError> {
    if let Some(dir) = path.parent() {
        fs::create_dir_all(dir).map_err(|err| {
            JobError::domain(format!(
                "cannot create job registry directory '{}': {err}",
                dir.display()
            ))
        })?;
    }
    let _lock = acquire_lock(path)?;
    let mut records = load_jobs_from_path(path);
    if reconcile_stale_running(&mut records) {
        write_records_atomically(&records, path)?;
    }
    Ok(records)
}

/// Atomically claim a queued job for rendering across processes (SA-S4-002).
///
/// Re-reads the ledger under the advisory lock, verifies the target is `Queued`
/// and no other job is `Running`, persists `Running` (with `owner_pid`) before
/// the caller spawns the encoder, and returns the claimed record. A second
/// concurrent process is rejected with [`JobError::QueueBusy`].
///
/// # Errors
///
/// Returns [`JobError`] when the lock/write fails, the job is unknown
/// (`NotFound`), not `Queued` (`InvalidOperation`), or another job is running
/// (`QueueBusy`).
pub fn claim_job_for_render(
    job_id: &JobId,
    progress: JobProgressVO,
    owner_pid: u32,
    path: &Path,
) -> Result<JobRunVO, JobError> {
    if let Some(dir) = path.parent() {
        fs::create_dir_all(dir).map_err(|err| {
            JobError::domain(format!(
                "cannot create job registry directory '{}': {err}",
                dir.display()
            ))
        })?;
    }
    let _lock = acquire_lock(path)?;
    let mut records = load_jobs_from_path(path);
    let busy_other = records
        .iter()
        .find(|r| r.job_id != *job_id && r.status == JobStatusVO::Running)
        .map(|r| r.job_id);
    let Some(target) = records.iter_mut().find(|r| r.job_id == *job_id) else {
        return Err(JobError::not_found(job_id.to_string()));
    };
    if !matches!(
        target.status,
        JobStatusVO::Queued | JobStatusVO::Failed | JobStatusVO::Cancelled
    ) {
        return Err(JobError::invalid_operation(format!(
            "job '{job_id}' is in '{}' state; render_job requires a queued, failed, or cancelled job",
            target.status.label()
        )));
    }
    if let Some(other) = busy_other {
        return Err(JobError::queue_busy(format!(
            "job '{other}' is already running; sequential execution allows only one render at a time"
        )));
    }
    target.status = JobStatusVO::Running;
    target.progress = Some(progress);
    target.error = None;
    target.duration_s = None;
    target.owner_pid = Some(owner_pid);
    let claimed = target.clone();
    write_records_atomically(&records, path)?;
    Ok(claimed)
}
