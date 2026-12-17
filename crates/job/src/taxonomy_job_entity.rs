//! `psd-job` — Job domain entity.
//!
//! AES704: entities carry an identity VO; all domain fields are VOs.
//! The entity models a job through its lifecycle.

use psd_shared::taxonomy_common_vo::Uuid as SharedUuid;

use crate::taxonomy_job_vo::{
    InputPathVO, JobConfigVO, JobErrorDetailVO, JobProgressVO, JobStatusVO, OutputPathVO,
};

/// Identity value object for a job (leaf VO encapsulating a shared `Uuid`).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub struct JobId(SharedUuid);

impl JobId {
    /// Construct a `JobId` from a shared `Uuid`.
    #[must_use]
    pub const fn new(id: SharedUuid) -> Self {
        Self(id)
    }

    /// Return the inner shared `Uuid`.
    #[must_use]
    pub const fn as_shared_uuid(self) -> SharedUuid {
        self.0
    }
}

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
