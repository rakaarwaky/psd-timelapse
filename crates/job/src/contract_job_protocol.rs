//! Contract protocols for the Job feature.
//!
//! One file per member: every protocol the Job boundary publishes lives here.
//! `IJobAggregate` is the capability seam (AES402); the remaining classes are
//! the per-verb seams the orchestrator injects. Capabilities are stateless
//! units, so the shared [`JobRegistry`] travels through each call: the agent
//! owns it and passes it down.

use crate::taxonomy_job_vo::JobId;

use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_request::JobRequestVO;
use crate::taxonomy_job_vo::{JobConfigVO, JobListItemVO, JobProgressVO, JobRunVO};
use crate::taxonomy_job_entity::JobRegistry;

/// Protocol for starting a new job.
pub trait IJobRunProtocol: Send + Sync {
    /// Start a new job for the given request against the shared registry.
    fn run_job(
        &self,
        registry: &JobRegistry,
        request: &JobRequestVO,
        config: &JobConfigVO,
    ) -> Result<JobRunVO, JobError>;
}

/// Protocol for reading the list of known jobs.
pub trait IJobListProtocol: Send + Sync {
    /// List all known jobs from the shared registry.
    fn list_jobs(&self, registry: &JobRegistry) -> Result<Vec<JobListItemVO>, JobError>;
}

/// Protocol for reading live telemetry for a running job.
pub trait IJobStatusProtocol: Send + Sync {
    /// Query live telemetry for the given job id.
    fn status(&self, registry: &JobRegistry, job_id: JobId) -> Result<JobProgressVO, JobError>;
}

/// Protocol for cancelling a running or queued job.
pub trait IJobCancelProtocol: Send + Sync {
    /// Cancel the given job id.
    fn cancel_job(&self, registry: &JobRegistry, job_id: JobId) -> Result<JobListItemVO, JobError>;
}

/// Protocol for rendering a queued job via EffectCraft (MP4 or PNG sequence).
pub trait IJobRenderProtocol: Send + Sync {
    /// Render the given job id against the shared registry with an optional
    /// format override (`"mp4"` or `"png-sequence"`).
    ///
    /// `frame` is the optional single-frame index (`--frame N`); when `Some`,
    /// only that frame is rendered as a PNG image (forcing PNG format).
    fn render_job(
        &self,
        registry: &JobRegistry,
        job_id: JobId,
        format: Option<&str>,
        frame: Option<u32>,
    ) -> Result<JobRunVO, JobError>;
}
