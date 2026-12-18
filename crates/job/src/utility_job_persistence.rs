//! Filesystem persistence for the Job registry.
//!
//! Stores all `JobRunVO` records as a single JSON array in the XDG data dir
//! so that job IDs created by `job run` are queryable in subsequent CLI
//! invocations.

use std::fs;
use std::path::PathBuf;

use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;

use crate::taxonomy_job_vo::{JobRegistry, JobRunVO};

const JOB_REGISTRY_FILE: &str = "jobs.json";

/// Path where the persisted job registry is stored.
#[must_use]
pub fn job_registry_path() -> PathBuf {
    XDGPaths::data_dir().join(JOB_REGISTRY_FILE)
}

/// Load persisted job records from disk.
///
/// Returns an empty vector if the file does not exist or is not valid JSON.
#[must_use]
pub fn load_jobs() -> Vec<JobRunVO> {
    let path = job_registry_path();
    let raw = match fs::read_to_string(&path) {
        Ok(raw) => raw,
        Err(_) => return Vec::new(),
    };
    serde_json::from_str(&raw).unwrap_or_default()
}

/// Load persisted jobs and return a populated [`JobRegistry`].
#[must_use]
pub fn load_registry() -> JobRegistry {
    JobRegistry::from_records(load_jobs())
}

/// Save all records from `registry` to the XDG data dir JSON file.
///
/// Silently ignores I/O failures so a disk error does not abort the CLI verb.
pub fn save_registry(registry: &JobRegistry) {
    let path = job_registry_path();
    let parent = path.parent();
    if let Some(dir) = parent {
        let _ = fs::create_dir_all(dir);
    }
    let records = registry.snapshot();
    let json = match serde_json::to_string_pretty(&records) {
        Ok(json) => json,
        Err(_) => return,
    };
    let _ = fs::write(&path, json);
}
