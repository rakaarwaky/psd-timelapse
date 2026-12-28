//! `psd-job` — Job domain entity.
//!
//! AES704: entities carry an identity VO; all domain fields are VOs.
//! The entity models a job through its lifecycle.
//!
//! Also holds [`JobRegistry`], the in-memory stateful repository of
//! [`JobRunVO`] records shared across the Job capability suite.

use psd_shared::taxonomy_common_vo::Uuid as SharedUuid;

use std::sync::Mutex;

use crate::taxonomy_job_vo::{
    InputPathVO, JobConfigVO, JobErrorDetailVO, JobId, JobListItemVO, JobProgressVO, JobRunVO,
    JobStatusVO, OutputPathVO,
};

/// A Job entity: the central domain object representing a single job execution.
#[derive(Debug, Clone)]
pub struct Job {
    /// Job identifier (identity VO).
    pub id: JobId,
    /// Current lifecycle status.
    pub status: JobStatusVO,
    /// Input PSD file path.
    pub input_path: InputPathVO,
    /// Output MP4 file path.
    pub output_path: OutputPathVO,
    /// Live telemetry snapshot, if available.
    pub progress: Option<JobProgressVO>,
    /// Error detail, if the job failed.
    pub error: Option<JobErrorDetailVO>,
    /// Configuration used to run this job.
    pub config: JobConfigVO,
}

impl Job {
    /// Construct a new Job entity.
    #[must_use]
    pub fn new(
        id: JobId,
        status: JobStatusVO,
        input_path: impl Into<String>,
        output_path: impl Into<String>,
        config: JobConfigVO,
    ) -> Self {
        Self {
            id,
            status,
            input_path: InputPathVO(input_path.into()),
            output_path: OutputPathVO(output_path.into()),
            progress: None,
            error: None,
            config,
        }
    }

    /// Return the inner shared `Uuid` from the job's identity.
    #[must_use]
    pub fn uuid(self) -> SharedUuid {
        self.id.as_shared_uuid()
    }

    /// Set the progress telemetry.
    #[must_use]
    pub fn with_progress(mut self, progress: JobProgressVO) -> Self {
        self.progress = Some(progress);
        self
    }

    /// Set the error detail.
    #[must_use]
    pub fn with_error(mut self, error: impl Into<String>) -> Self {
        self.error = Some(JobErrorDetailVO(error.into()));
        self
    }
}

/// In-memory registry shared across the Job capability suite.
///
/// Holds one [`JobRunVO`] per running or finished job; the agent wires one
/// registry into every capability so run/render/list/status/cancel see the same state.
#[derive(Debug, Default)]
pub struct JobRegistry {
    inner: Mutex<Vec<JobRunVO>>,
}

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
