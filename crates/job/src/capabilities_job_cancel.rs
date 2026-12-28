//! Job cancel capability: cancel a running or queued job.
//!
//! Implements `IJobCancelProtocol` for the Job feature.

use crate::contract_job_protocol::IJobCancelProtocol;
use crate::contract_job_protocol::IJobRegistryProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_vo::JobId;
use crate::taxonomy_job_vo::{JobListItemVO, JobProgressVO, JobStatusVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that cancels a running or queued job.
#[derive(Debug, Default, Clone, Copy)]
pub struct CapabilitiesJobCancel;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobCancelProtocol for CapabilitiesJobCancel {
    fn cancel_job(
        &self,
        registry: &dyn IJobRegistryProtocol,
        job_id: JobId,
    ) -> Result<JobListItemVO, JobError> {
        let run = registry
            .get(&job_id)
            .ok_or_else(|| JobError::new(format!("no job found for id '{job_id}'")))?;

        // Only queued or running jobs can be cancelled.
        if !matches!(run.status, JobStatusVO::Queued | JobStatusVO::Running) {
            return Err(JobError::new(format!(
                "job '{}' is in terminal state '{}' and cannot be cancelled",
                job_id,
                run.status.label()
            )));
        }

        registry.update_progress(
            &job_id,
            JobStatusVO::Cancelled,
            JobProgressVO::new(job_id, "cancelled", 0, "job cancelled"),
            None,
            None,
        );
        let updated = registry
            .get(&job_id)
            .ok_or_else(|| JobError::new("job vanished during cancel".to_owned()))?;

        Ok(JobListItemVO::new(
            updated.job_id,
            updated.status,
            &updated.input_path.0,
            &updated.output_path.0,
        ))
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesJobCancel {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
