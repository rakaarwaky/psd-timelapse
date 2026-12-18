//! Job status capability: read live telemetry for a running job.
//!
//! Implements `IJobStatusProtocol` for the Job feature.

use crate::contract_job_protocol::IJobStatusProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_vo::{JobId, JobProgressVO, JobRegistry, JobStatusVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that reads live telemetry for a specific running job.
#[derive(Debug, Default, Clone, Copy)]
pub struct CapabilitiesJobStatus;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobStatusProtocol for CapabilitiesJobStatus {
    fn status(&self, registry: &JobRegistry, job_id: JobId) -> Result<JobProgressVO, JobError> {
        let run = registry
            .get(&job_id)
            .ok_or_else(|| JobError::new(format!("no job found for id '{job_id}'")))?;

        let stage = match run.status {
            JobStatusVO::Queued => "queued",
            JobStatusVO::Running => "running",
            JobStatusVO::Completed => "completed",
            JobStatusVO::Cancelled => "cancelled",
            JobStatusVO::Failed => "failed",
        };

        // Use the stored progress snapshot if available; otherwise fall back to
        // 0% (or 100% once terminal state is reached).
        let percent = match &run.progress {
            Some(progress) => progress.percent,
            None => {
                if matches!(run.status, JobStatusVO::Completed) {
                    100
                } else {
                    0
                }
            }
        };

        Ok(JobProgressVO::new(
            job_id,
            stage.to_owned(),
            percent,
            format!("status: {}", run.status.label()),
        ))
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesJobStatus {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
