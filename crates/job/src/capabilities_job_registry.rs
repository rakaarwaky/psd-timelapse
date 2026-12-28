//! In-memory Job registry capability.

use std::sync::Mutex;

use crate::contract_job_protocol::IJobRegistryProtocol;
use crate::taxonomy_job_vo::{
    JobErrorDetailVO, JobId, JobListItemVO, JobProgressVO, JobRunVO, JobStatusVO, OutputPathVO,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// In-memory registry shared across the Job capability suite.
///
/// Holds one [`JobRunVO`] per running or finished job; the agent wires one
/// registry into every capability so run/render/list/status/cancel see the same state.
#[derive(Debug, Default)]
pub struct JobRegistry {
    inner: Mutex<Vec<JobRunVO>>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobRegistryProtocol for JobRegistry {
    fn insert(&self, run: JobRunVO) {
        Self::insert(self, run);
    }
    fn get(&self, job_id: &JobId) -> Option<JobRunVO> {
        Self::get(self, job_id)
    }
    fn update_progress(
        &self,
        job_id: &JobId,
        status: JobStatusVO,
        progress: JobProgressVO,
        error: Option<JobErrorDetailVO>,
        output_path: Option<OutputPathVO>,
    ) {
        Self::update_progress(self, job_id, status, progress, error, output_path);
    }
    fn try_transition_from_queued(
        &self,
        job_id: &JobId,
        progress: JobProgressVO,
    ) -> Result<JobRunVO, Option<JobStatusVO>> {
        Self::try_transition_from_queued(self, job_id, progress)
    }
    fn list_items(&self) -> Vec<JobListItemVO> {
        Self::list_items(self)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl JobRegistry {
    /// Construct an empty registry.
    #[must_use]
    pub const fn new() -> Self {
        Self {
            inner: Mutex::new(Vec::new()),
        }
    }

    /// Construct a registry pre-populated with `records`.
    #[must_use]
    pub fn from_records(records: Vec<JobRunVO>) -> Self {
        Self {
            inner: Mutex::new(records),
        }
    }

    /// Return a snapshot of all raw records (for persistence).
    #[must_use]
    pub fn snapshot(&self) -> Vec<JobRunVO> {
        let guard = self
            .inner
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        guard.clone()
    }

    /// Insert a new job record.
    pub fn insert(&self, run: JobRunVO) {
        let mut guard = self
            .inner
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        guard.push(run);
    }

    /// Find a job by id, if present.
    #[must_use]
    pub fn get(&self, job_id: &JobId) -> Option<JobRunVO> {
        let guard = self
            .inner
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        guard.iter().find(|run| run.job_id == *job_id).cloned()
    }

    /// Update the status of a job in place.
    pub fn update_status(&self, job_id: &JobId, status: JobStatusVO) {
        let mut guard = self
            .inner
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        if let Some(run) = guard.iter_mut().find(|run| run.job_id == *job_id) {
            run.status = status;
        }
    }

    /// Update the status, progress snapshot, optional error, and optional
    /// output path of a job in place under a single lock acquisition.
    pub fn update_progress(
        &self,
        job_id: &JobId,
        status: JobStatusVO,
        progress: JobProgressVO,
        error: Option<JobErrorDetailVO>,
        output_path: Option<OutputPathVO>,
    ) {
        let mut guard = self
            .inner
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        if let Some(run) = guard.iter_mut().find(|run| run.job_id == *job_id) {
            run.status = status;
            run.progress = Some(progress);
            run.error = error;
            if let Some(path) = output_path {
                run.output_path = path;
            }
        }
    }

    /// Atomically transition a `Queued` job to `Running` under a single lock acquisition.
    ///
    /// Returns `Ok(updated_run)` if the job was `Queued`, `Err(None)` if no job
    /// exists with `job_id`, or `Err(Some(actual_status))` if the job was in a
    /// non-`Queued` state.
    pub fn try_transition_from_queued(
        &self,
        job_id: &JobId,
        progress: JobProgressVO,
    ) -> Result<JobRunVO, Option<JobStatusVO>> {
        let mut guard = self
            .inner
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        let Some(run) = guard.iter_mut().find(|run| run.job_id == *job_id) else {
            return Err(None);
        };
        if run.status != JobStatusVO::Queued {
            return Err(Some(run.status));
        }
        run.status = JobStatusVO::Running;
        run.progress = Some(progress);
        run.error = None;
        Ok(run.clone())
    }

    /// Snapshot all records as list items.
    #[must_use]
    pub fn list_items(&self) -> Vec<JobListItemVO> {
        let guard = self
            .inner
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        guard
            .iter()
            .map(|run| {
                JobListItemVO::new(
                    run.job_id,
                    run.status,
                    &run.input_path.0,
                    &run.output_path.0,
                )
            })
            .collect()
    }
}
