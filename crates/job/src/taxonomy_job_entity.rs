//! `psd-job` — Job domain entity.
//!
//! AES704: entities carry an identity VO; all domain fields are VOs.
//! The entity models a job through its lifecycle.

use psd_shared::taxonomy_common_vo::Uuid as SharedUuid;

use crate::taxonomy_job_identity::{
    JobErrorDetailVO, JobId, InputPathVO, OutputPathVO,
};
use crate::taxonomy_job_vo::{JobConfigVO, JobProgressVO, JobStatusVO};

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
