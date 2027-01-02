//! Job cancel capability: cancel a running or queued job.
//!
//! Implements `IJobCancelProtocol` for the Job feature. Cancellation is a
//! single-lock atomic transition (`try_cancel`) so it cannot race a render
//! claim or completion into a Cancelled-over-Completed state (BE-S3-005).

use crate::contract_job_protocol::IJobCancelProtocol;
use crate::contract_job_protocol::IJobRegistryProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_vo::JobId;
use crate::taxonomy_job_vo::JobListItemVO;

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
        let (updated, _previous) = registry
            .try_cancel(&job_id)
            .map_err(|actual| match actual {
                None => JobError::not_found(job_id.to_string()),
                Some(status) => JobError::terminal_state(job_id.to_string(), status.label()),
            })?;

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
