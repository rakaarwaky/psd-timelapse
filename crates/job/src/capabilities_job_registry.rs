//! In-memory Job registry capability.

use std::path::PathBuf;
use std::sync::Mutex;

use crate::contract_job_protocol::IJobRegistryProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_vo::{
    JobErrorDetailVO, JobId, JobListItemVO, JobProgressVO, JobRunVO, JobStatusVO, OutputPathVO,
};
use crate::utility_job_persistence as persistence;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// In-memory registry shared across the Job capability suite.
///
/// Holds one [`JobRunVO`] per running or finished job; the agent wires one
/// registry into every capability so run/render/list/status/cancel see the same state.
/// When constructed with a persisted path (production container), `refresh`
/// reloads the on-disk ledger so a long-lived TUI sees cross-process changes.
#[derive(Debug, Default)]
pub struct JobRegistry {
    inner: Mutex<Vec<JobRunVO>>,
    persisted_path: Option<PathBuf>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobRegistryProtocol for JobRegistry {
    fn insert(&self, run: JobRunVO) {
        Self::insert(self, run);
    }
    fn replace_record(&self, run: JobRunVO) {
        Self::replace_record(self, run);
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
    ) -> Result<JobRunVO, JobError> {
        Self::try_transition_from_queued(self, job_id, progress)
    }
    fn try_cancel(&self, job_id: &JobId) -> Result<(JobRunVO, JobStatusVO), Option<JobStatusVO>> {
        Self::try_cancel(self, job_id)
    }
    fn try_finish(
        &self,
        job_id: &JobId,
        status: JobStatusVO,
        progress: JobProgressVO,
        error: Option<JobErrorDetailVO>,
        output_path: Option<OutputPathVO>,
        duration_s: Option<f64>,
    ) -> bool {
        Self::try_finish(
            self,
            job_id,
            status,
            progress,
            error,
            output_path,
            duration_s,
        )
    }
    fn is_persistent(&self) -> bool {
        self.persisted_path.is_some()
    }
    fn refresh(&self) -> Result<(), JobError> {
        Self::refresh(self)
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
            persisted_path: None,
        }
    }

    /// Construct a registry pre-populated with `records`.
    #[must_use]
    pub fn from_records(records: Vec<JobRunVO>) -> Self {
        Self {
            inner: Mutex::new(records),
            persisted_path: None,
        }
    }

    /// Enable disk-backed refresh/reload from `path` (production container).
    #[must_use]
    pub fn with_persisted_path(mut self, path: PathBuf) -> Self {
        self.persisted_path = Some(path);
        self
    }

    /// Return a snapshot of all raw records (for persistence).
    #[must_use]
    pub fn snapshot(&self) -> Vec<JobRunVO> {
        let guard = self.lock();
        guard.clone()
    }

    fn lock(&self) -> std::sync::MutexGuard<'_, Vec<JobRunVO>> {
        self.inner
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner())
    }

    /// Insert a new job record, enforcing the registry capacity policy.
    pub fn insert(&self, run: JobRunVO) {
        let mut guard = self.lock();
        guard.push(run);
        persistence::evict_overflow_records(&mut guard);
    }

    /// Insert or replace a record by identity (mirrors a persisted claim).
    pub fn replace_record(&self, run: JobRunVO) {
        let mut guard = self.lock();
        if let Some(existing) = guard.iter_mut().find(|r| r.job_id == run.job_id) {
            *existing = run;
        } else {
            guard.push(run);
            persistence::evict_overflow_records(&mut guard);
        }
    }

    /// Find a job by id, if present.
    #[must_use]
    pub fn get(&self, job_id: &JobId) -> Option<JobRunVO> {
        let guard = self.lock();
        guard.iter().find(|run| run.job_id == *job_id).cloned()
    }

    /// Update the status of a job in place.
    pub fn update_status(&self, job_id: &JobId, status: JobStatusVO) {
        let mut guard = self.lock();
        if let Some(run) = guard.iter_mut().find(|run| run.job_id == *job_id) {
            run.status = status;
        }
    }

    /// Update the status, progress snapshot, optional error, and optional
    /// output path of a job in place under a single lock acquisition.
    ///
    /// A terminal record is never transitioned to a different status: once a job
    /// is `Completed`/`Failed`/`Cancelled`, progress/completion writes cannot
    /// resurrect it (FR-JOB-003). Re-applying the same terminal status refreshes
    /// its telemetry.
    pub fn update_progress(
        &self,
        job_id: &JobId,
        status: JobStatusVO,
        progress: JobProgressVO,
        error: Option<JobErrorDetailVO>,
        output_path: Option<OutputPathVO>,
    ) {
        let mut guard = self.lock();
        if let Some(run) = guard.iter_mut().find(|run| run.job_id == *job_id) {
            if run.status.is_terminal() && status != run.status {
                return;
            }
            run.status = status;
            run.progress = Some(progress);
            run.error = error;
            if let Some(path) = output_path {
                run.output_path = path;
            }
        }
    }

    /// Atomically transition a `Queued` job to `Running` under a single lock
    /// acquisition, enforcing the registry-wide sequential guard.
    ///
    /// # Errors
    ///
    /// `NotFound` when the id is unknown, `InvalidOperation` when the job is not
    /// `Queued`, `QueueBusy` when another job is already `Running`.
    pub fn try_transition_from_queued(
        &self,
        job_id: &JobId,
        progress: JobProgressVO,
    ) -> Result<JobRunVO, JobError> {
        let mut guard = self.lock();
        let busy_other = guard
            .iter()
            .find(|r| r.job_id != *job_id && r.status == JobStatusVO::Running)
            .map(|r| r.job_id);
        let Some(run) = guard.iter_mut().find(|run| run.job_id == *job_id) else {
            return Err(JobError::not_found(job_id.to_string()));
        };
        if !matches!(
            run.status,
            JobStatusVO::Queued | JobStatusVO::Failed | JobStatusVO::Cancelled
        ) {
            return Err(JobError::invalid_operation(format!(
                "job '{job_id}' is in '{}' state; render_job requires a queued, failed, or cancelled job",
                run.status.label()
            )));
        }
        if let Some(other) = busy_other {
            return Err(JobError::queue_busy(format!(
                "job '{other}' is already running; sequential execution allows only one render at a time"
            )));
        }
        run.status = JobStatusVO::Running;
        run.progress = Some(progress);
        run.error = None;
        run.duration_s = None;
        Ok(run.clone())
    }

    /// Atomically cancel a `Queued`/`Running` job under a single lock.
    ///
    /// # Errors
    ///
    /// `Err(None)` when the id is unknown; `Err(Some(status))` when terminal.
    pub fn try_cancel(
        &self,
        job_id: &JobId,
    ) -> Result<(JobRunVO, JobStatusVO), Option<JobStatusVO>> {
        let mut guard = self.lock();
        let Some(run) = guard.iter_mut().find(|run| run.job_id == *job_id) else {
            return Err(None);
        };
        if run.status.is_terminal() {
            return Err(Some(run.status));
        }
        let previous = run.status;
        run.status = JobStatusVO::Cancelled;
        run.progress = Some(JobProgressVO::new(*job_id, "cancelled", 0, "job cancelled"));
        run.error = None;
        run.owner_pid = None;
        Ok((run.clone(), previous))
    }

    /// Atomically finish a `Running` job with a terminal status under one lock.
    ///
    /// Returns `false` (no write) when the job is not `Running` — e.g. it was
    /// cancelled mid-render — so completion/failure never overwrites a terminal
    /// record. `duration_s` is recorded on the record when provided.
    pub fn try_finish(
        &self,
        job_id: &JobId,
        status: JobStatusVO,
        progress: JobProgressVO,
        error: Option<JobErrorDetailVO>,
        output_path: Option<OutputPathVO>,
        duration_s: Option<f64>,
    ) -> bool {
        let mut guard = self.lock();
        let Some(run) = guard.iter_mut().find(|run| run.job_id == *job_id) else {
            return false;
        };
        if run.status != JobStatusVO::Running {
            return false;
        }
        run.status = status;
        run.progress = Some(progress);
        run.error = error;
        run.owner_pid = None;
        if let Some(path) = output_path {
            run.output_path = path;
        }
        if let Some(seconds) = duration_s {
            run.duration_s = Some(crate::taxonomy_job_vo::JobDurationVO(seconds));
        }
        true
    }

    /// Reload the persisted ledger (no-op for a memory-only registry).
    ///
    /// # Errors
    ///
    /// Propagates [`JobError`] from the locked reload/reconcile.
    pub fn refresh(&self) -> Result<(), JobError> {
        let Some(path) = self.persisted_path.clone() else {
            return Ok(());
        };
        let mut records = persistence::reload_reconciled(&path)?;
        let mut guard = self.lock();
        for record in &mut records {
            if record.status != JobStatusVO::Running {
                continue;
            }
            if let Some(local) = guard.iter().find(|run| {
                run.job_id == record.job_id
                    && run.status == JobStatusVO::Running
                    && run.owner_pid == record.owner_pid
            }) && local.progress.as_ref().map_or(0, |p| p.percent)
                > record.progress.as_ref().map_or(0, |p| p.percent)
            {
                record.progress.clone_from(&local.progress);
            }
        }
        *guard = records;
        Ok(())
    }

    /// Snapshot all records as list items.
    #[must_use]
    pub fn list_items(&self) -> Vec<JobListItemVO> {
        let guard = self.lock();
        guard
            .iter()
            .map(|run| {
                let item = JobListItemVO::new(
                    run.job_id,
                    run.status,
                    &run.input_path.0,
                    &run.output_path.0,
                );
                match run.duration_s {
                    Some(duration) => item.with_duration(duration.0),
                    None => item,
                }
            })
            .collect()
    }
}
