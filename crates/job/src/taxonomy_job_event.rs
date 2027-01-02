//! `psd-job` — Domain events for the Job feature.
//!
//! AES705: events are immutable, carry VO payload fields only.

use crate::taxonomy_job_vo::{JobDurationVO, JobErrorDetailVO, JobId, JobStatusVO};

/// Emitted when a new job is created and added to the registry.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct JobCreated {
    /// Identifier of the newly created job.
    pub job_id: JobId,
    /// Status at creation time (always `Queued`).
    pub status: JobStatusVO,
}

impl JobCreated {
    /// Construct a `JobCreated` event.
    #[must_use]
    pub fn new(job_id: JobId, status: JobStatusVO) -> Self {
        Self { job_id, status }
    }
}

/// Emitted when a job transitions to `Completed`.
#[derive(Debug, Clone, PartialEq)]
pub struct JobCompleted {
    /// Identifier of the job.
    pub job_id: JobId,
    /// Wall-clock duration in seconds.
    pub duration: JobDurationVO,
}

impl JobCompleted {
    /// Construct a `JobCompleted` event.
    #[must_use]
    pub fn new(job_id: JobId, duration_s: f64) -> Self {
        Self {
            job_id,
            duration: JobDurationVO(duration_s),
        }
    }
}

/// Emitted when a job transitions to `Failed`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct JobFailed {
    /// Identifier of the job.
    pub job_id: JobId,
    /// Error message captured at failure time.
    pub error: JobErrorDetailVO,
}

impl JobFailed {
    /// Construct a `JobFailed` event.
    #[must_use]
    pub fn new(job_id: JobId, error: impl Into<String>) -> Self {
        Self {
            job_id,
            error: JobErrorDetailVO(error.into()),
        }
    }
}

/// Emitted when a job is cancelled by the user.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct JobCancelled {
    /// Identifier of the job.
    pub job_id: JobId,
    /// Status before cancellation (always `Queued` or `Running`).
    pub previous_status: JobStatusVO,
}

impl JobCancelled {
    /// Construct a `JobCancelled` event.
    #[must_use]
    pub fn new(job_id: JobId, previous_status: JobStatusVO) -> Self {
        Self {
            job_id,
            previous_status,
        }
    }
}

/// One job domain event delivered to the orchestrator's event sink (FR-JOB-001/003/004).
///
/// The sink is a telemetry seam: the production container logs events, tests
/// record them. Events are immutable VO payloads (AES705).
#[derive(Debug, Clone, PartialEq)]
pub enum JobEvent {
    /// A new job was created and queued.
    Created(JobCreated),
    /// A job finished rendering successfully.
    Completed(JobCompleted),
    /// A job failed.
    Failed(JobFailed),
    /// A job was cancelled by the operator.
    Cancelled(JobCancelled),
}
