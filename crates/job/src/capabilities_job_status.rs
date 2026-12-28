//! Job status capability: read live telemetry for a running job.
//!
//! Implements `IJobStatusProtocol` for the Job feature.

use crate::contract_job_protocol::IJobRegistryProtocol;
use crate::contract_job_protocol::IJobStatusProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_vo::{JobId, JobProgressVO, JobStageVO, JobStatusVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that reads live telemetry for a specific running job.
#[derive(Debug, Default, Clone, Copy)]
pub struct CapabilitiesJobStatus;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobStatusProtocol for CapabilitiesJobStatus {
    fn status(
        &self,
        registry: &dyn IJobRegistryProtocol,
        job_id: JobId,
    ) -> Result<JobProgressVO, JobError> {
        let run = registry
            .get(&job_id)
            .ok_or_else(|| JobError::new(format!("no job found for id '{job_id}'")))?;

        // Use the stored progress snapshot if available, keeping `stage` aligned
        // with terminal/non-running statuses so `job status` never reports a
        // stale stage (e.g. `queued` after `job cancel`).
        let status_label = run.status.label();
        let progress = match run.progress {
            Some(mut progress) => {
                if run.status != JobStatusVO::Running
                    && !matches!(
                        (run.status, progress.stage.0.as_str()),
                        (JobStatusVO::Completed, "rendered" | "completed")
                    )
                {
                    progress.stage = JobStageVO(status_label.to_owned());
                }
                progress
            }
            None => {
                let percent = if matches!(run.status, JobStatusVO::Completed) {
                    100
                } else {
                    0
                };
                JobProgressVO::new(
                    job_id,
                    status_label.to_owned(),
                    percent,
                    format!("status: {status_label}"),
                )
            }
        };

        Ok(progress)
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
