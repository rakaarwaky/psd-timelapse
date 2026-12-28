//! Filesystem persistence for the Job registry.
//!
//! Stores all `JobRunVO` records as a single JSON array in the XDG data dir
//! so that job IDs created by `job run` are queryable in subsequent CLI
//! invocations.

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicU64, Ordering};

use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;

use crate::taxonomy_job_vo::{JobId, JobRunVO};
use crate::taxonomy_job_entity::JobRegistry;

const JOB_REGISTRY_FILE: &str = "jobs.json";
static TMP_COUNTER: AtomicU64 = AtomicU64::new(0);

/// Path where the persisted job registry is stored.
#[must_use]
pub fn job_registry_path() -> PathBuf {
    XDGPaths::data_dir().join(JOB_REGISTRY_FILE)
}

/// Load persisted job records from a specific path.
///
/// Returns an empty vector if the file does not exist or is not valid JSON.
#[must_use]
pub fn load_jobs_from_path(path: &Path) -> Vec<JobRunVO> {
    let raw = match fs::read_to_string(path) {
        Ok(raw) => raw,
        Err(_) => return Vec::new(),
    };
    serde_json::from_str(&raw).unwrap_or_default()
}

/// Load persisted job records from disk.
///
/// Returns an empty vector if the file does not exist or is not valid JSON.
#[must_use]
pub fn load_jobs() -> Vec<JobRunVO> {
    load_jobs_from_path(&job_registry_path())
}

/// Load persisted jobs and return a populated [`JobRegistry`].
#[must_use]
pub fn load_registry() -> JobRegistry {
    JobRegistry::from_records(load_jobs())
}

/// Merge and persist a single job record from `registry` into the on-disk
/// registry at `job_registry_path()`, preserving concurrent updates to other
/// jobs from separate CLI processes.
pub fn save_job_record(registry: &JobRegistry, job_id: JobId) {
    let Some(record) = registry.get(&job_id) else {
        return;
    };
    upsert_job_record_at_path(&record, &job_registry_path());
}

/// Upsert a single [`JobRunVO`] into `path` under an advisory file lock.
pub fn upsert_job_record_at_path(record: &JobRunVO, path: &Path) {
    if let Some(dir) = path.parent() {
        let _ = fs::create_dir_all(dir);
    }
    let lock_path = path.with_extension("json.lock");
    let _lock = fs::OpenOptions::new()
        .create(true)
        .truncate(false)
        .read(true)
        .write(true)
        .open(&lock_path)
        .ok()
        .and_then(|file| file.lock().ok().map(|()| file));

    let mut records = load_jobs_from_path(path);
    if let Some(existing) = records.iter_mut().find(|r| r.job_id == record.job_id) {
        *existing = record.clone();
    } else {
        records.push(record.clone());
    }
    write_records_atomically(&records, path);
}

fn write_records_atomically(records: &[JobRunVO], path: &Path) {
    if let Some(dir) = path.parent() {
        let _ = fs::create_dir_all(dir);
    }
    let json = match serde_json::to_string_pretty(records) {
        Ok(json) => json,
        Err(_) => return,
    };
    let seq = TMP_COUNTER.fetch_add(1, Ordering::Relaxed);
    let tmp_path = path.with_extension(format!("json.tmp.{}.{seq}", std::process::id()));
    if fs::write(&tmp_path, &json).is_err() {
        let _ = fs::remove_file(&tmp_path);
        return;
    }
    if fs::rename(&tmp_path, path).is_err() {
        let _ = fs::remove_file(&tmp_path);
    }
}
