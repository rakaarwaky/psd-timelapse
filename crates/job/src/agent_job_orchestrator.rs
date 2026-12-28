//! Agent orchestrator for the Job feature.
//!
//! Coordinates the run/render/list/status/cancel capabilities into the
//! `IJobAggregate` single-entry-point surface (AES402/AES405).

use std::sync::Arc;

use crate::contract_job_aggregate::IJobAggregate;
use crate::contract_job_protocol::{
    IJobCancelProtocol, IJobListProtocol, IJobRegistryProtocol, IJobRenderProtocol,
    IJobRunProtocol, IJobStatusProtocol,
};
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_request::JobRequestVO;
use crate::taxonomy_job_response::JobResponseVO;
use crate::taxonomy_job_vo::JobId;
use crate::taxonomy_job_vo::{JobConfigVO, JobOperationVO};
use crate::utility_job_persistence as persistence;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Job orchestrator implementing the `IJobAggregate` contract.
///
/// Owns one shared [`IJobRegistryProtocol`] and the five capability seams
/// (AES405: exactly one capability seam per verb family, no storage-only
/// fields beyond the coordination state).
pub struct JobOrchestrator {
    runner: Arc<dyn IJobRunProtocol>,
    lister: Arc<dyn IJobListProtocol>,
    statuser: Arc<dyn IJobStatusProtocol>,
    canceller: Arc<dyn IJobCancelProtocol>,
    renderer: Arc<dyn IJobRenderProtocol>,
    registry: Arc<dyn IJobRegistryProtocol>,
    config: JobConfigVO,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobAggregate for JobOrchestrator {
    fn execute(&self, request: JobRequestVO) -> Result<JobResponseVO, JobError> {
        match request.operation {
            JobOperationVO::Run => {
                let run = self
                    .runner
                    .run_job(self.registry.as_ref(), &request, &self.config)?;
                persistence::save_job_record(self.registry.get(&run.job_id));
                Ok(JobResponseVO::RunCreated(run))
            }
            JobOperationVO::Render => {
                let job_id: JobId = request.job_id.ok_or_else(|| {
                    JobError::domain("render operation requires a job_id".to_owned())
                })?;
                let result = self.renderer.render_job(
                    self.registry.as_ref(),
                    job_id,
                    request.render_format.as_deref(),
                    request.frame,
                );
                persistence::save_job_record(self.registry.get(&job_id));
                let run = result?;
                Ok(JobResponseVO::Rendered(run))
            }
            JobOperationVO::List => {
                let items = self.lister.list_jobs(self.registry.as_ref())?;
                Ok(JobResponseVO::JobList(items))
            }
            JobOperationVO::Status => {
                let job_id: JobId = request.job_id.ok_or_else(|| {
                    JobError::domain("status operation requires a job_id".to_owned())
                })?;
                let progress = self.statuser.status(self.registry.as_ref(), job_id)?;
                Ok(JobResponseVO::JobStatus(progress))
            }
            JobOperationVO::Cancel => {
                let job_id: JobId = request.job_id.ok_or_else(|| {
                    JobError::domain("cancel operation requires a job_id".to_owned())
                })?;
                let item = self.canceller.cancel_job(self.registry.as_ref(), job_id)?;
                persistence::save_job_record(self.registry.get(&job_id));
                Ok(JobResponseVO::Cancelled(item))
            }
        }
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl JobOrchestrator {
    /// Construct the orchestrator from its capability seams.
    #[must_use]
    pub fn new(
        runner: Arc<dyn IJobRunProtocol>,
        lister: Arc<dyn IJobListProtocol>,
        statuser: Arc<dyn IJobStatusProtocol>,
        canceller: Arc<dyn IJobCancelProtocol>,
        renderer: Arc<dyn IJobRenderProtocol>,
        registry: Arc<dyn IJobRegistryProtocol>,
        config: JobConfigVO,
    ) -> Self {
        Self {
            runner,
            lister,
            statuser,
            canceller,
            renderer,
            registry,
            config,
        }
    }
}
