//! Contract protocols for the Job feature.
//!
//! One file per member: every protocol the Job boundary publishes lives here.
//! `IJobAggregate` is the capability seam (AES402); the remaining classes are
//! the per-verb seams the orchestrator injects. Capabilities are stateless
//! units, so the shared [`IJobRegistryProtocol`] travels through each call: the agent
//! owns it and passes it down.

use std::path::Path;

use psd_compositor::taxonomy_compositor_vo::CompositedSceneVO;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;

use crate::taxonomy_job_vo::JobId;

use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_request::JobRequestVO;
use crate::taxonomy_job_vo::{
    JobConfigVO, JobErrorDetailVO, JobListItemVO, JobProgressVO, JobRunVO, JobStatusVO,
    OutputPathVO,
};

/// Thread-safe access to the job records shared by job capabilities.
pub trait IJobRegistryProtocol: Send + Sync {
    /// Insert a new job.
    fn insert(&self, run: JobRunVO);
    /// Insert or replace a job record by identity (mirrors a persisted claim).
    fn replace_record(&self, run: JobRunVO);
    /// Retrieve a job by identity.
    fn get(&self, job_id: &JobId) -> Option<JobRunVO>;
    /// Update the job status and associated telemetry atomically.
    ///
    /// A terminal record (`Completed`/`Failed`/`Cancelled`) is never transitioned
    /// to a different status by this call; progress/completion writes cannot
    /// resurrect a cancelled job (FR-JOB-003).
    fn update_progress(
        &self,
        job_id: &JobId,
        status: JobStatusVO,
        progress: JobProgressVO,
        error: Option<JobErrorDetailVO>,
        output_path: Option<OutputPathVO>,
    );
    /// Atomically claim a queued job for rendering under a single lock.
    ///
    /// Rejects with `JobError::NotFound` when the id is unknown,
    /// `JobError::InvalidOperation` when the job is not `Queued`, and
    /// `JobError::QueueBusy` when any other job is already `Running`
    /// (registry-wide sequential guard, SA-S4-002).
    fn try_transition_from_queued(
        &self,
        job_id: &JobId,
        progress: JobProgressVO,
    ) -> Result<JobRunVO, JobError>;
    /// Atomically cancel a `Queued`/`Running` job under a single lock.
    ///
    /// Returns the updated record plus its previous status. `Err(None)` when the
    /// id is unknown; `Err(Some(status))` when the job is already terminal.
    fn try_cancel(&self, job_id: &JobId) -> Result<(JobRunVO, JobStatusVO), Option<JobStatusVO>>;
    /// Atomically finish a `Running` job with a terminal status under one lock.
    ///
    /// Returns `true` when the transition applied (the job was `Running`),
    /// `false` when the job was already terminal (e.g. cancelled mid-render), so
    /// completion/failure writes never overwrite a terminal record.
    fn try_finish(
        &self,
        job_id: &JobId,
        status: JobStatusVO,
        progress: JobProgressVO,
        error: Option<JobErrorDetailVO>,
        output_path: Option<OutputPathVO>,
        duration_s: Option<f64>,
    ) -> bool;
    /// Whether refresh reads a persisted ledger.
    fn is_persistent(&self) -> bool;
    /// Reload the persisted registry (no-op when the registry is memory-only).
    ///
    /// Reconciles stale `Running` records whose owner process died, so a
    /// long-lived TUI sees jobs created/cancelled by other CLI processes
    /// (SA-S4-006) and crash recovery applies (BE-S3-006).
    fn refresh(&self) -> Result<(), JobError>;
    /// Return a snapshot of jobs as list items.
    fn list_items(&self) -> Vec<JobListItemVO>;
}

/// Protocol for starting a new job.
pub trait IJobRunProtocol: Send + Sync {
    /// Build a job record without publishing it to the registry.
    fn create_job(
        &self,
        request: &JobRequestVO,
        config: &JobConfigVO,
    ) -> Result<JobRunVO, JobError>;

    /// Start a new job for the given request against the shared registry.
    fn run_job(
        &self,
        registry: &dyn IJobRegistryProtocol,
        request: &JobRequestVO,
        config: &JobConfigVO,
    ) -> Result<JobRunVO, JobError> {
        let run = self.create_job(request, config)?;
        registry.insert(run.clone());
        Ok(run)
    }
}

/// Protocol for reading the list of known jobs.
pub trait IJobListProtocol: Send + Sync {
    /// List all known jobs from the shared registry.
    fn list_jobs(
        &self,
        registry: &dyn IJobRegistryProtocol,
    ) -> Result<Vec<JobListItemVO>, JobError>;
}

/// Protocol for reading live telemetry for a running job.
pub trait IJobStatusProtocol: Send + Sync {
    /// Query live telemetry for the given job id.
    fn status(
        &self,
        registry: &dyn IJobRegistryProtocol,
        job_id: JobId,
    ) -> Result<JobProgressVO, JobError>;
}

/// Protocol for cancelling a running or queued job.
pub trait IJobCancelProtocol: Send + Sync {
    /// Cancel the given job id.
    fn cancel_job(
        &self,
        registry: &dyn IJobRegistryProtocol,
        job_id: JobId,
    ) -> Result<JobListItemVO, JobError>;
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
        registry: &dyn IJobRegistryProtocol,
        job_id: JobId,
        format: Option<&str>,
        frame: Option<u32>,
    ) -> Result<JobRunVO, JobError>;
}

/// Protocol for validating a PSD and preparing its EffectCraft scene.
pub trait IJobPrepareProtocol: Send + Sync {
    /// Validate the PSD at `input_path` through the scripting stage.
    fn validate_psd(&self, input_path: &str) -> Result<(), JobError>;

    /// Prepare the `.ecproj` scene for `psd_path` in `work_dir`, wiring the
    /// scripting, animator, and compositor stages.
    fn prepare_scene(
        &self,
        psd_path: &Path,
        work_dir: &Path,
        transport: Option<EffectcraftTransportConfig>,
    ) -> Result<CompositedSceneVO, JobError>;
}

/// Telemetry sink for job domain events (FR-JOB-001/003/004 Event rows).
///
/// The orchestrator emits `JobEvent`s through this seam; the production
/// container logs them and tests record them. Kept as a closure alias so the
/// agent depends only on a contract-level type, not a concrete subscriber.
pub type JobEventSink = std::sync::Arc<dyn Fn(crate::taxonomy_job_event::JobEvent) + Send + Sync>;
