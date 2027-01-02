//! Job list capability: read the list of known jobs.
//!
//! Implements `IJobListProtocol` for the Job feature.

use crate::contract_job_protocol::IJobListProtocol;
use crate::contract_job_protocol::IJobRegistryProtocol;
use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_vo::JobListItemVO;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that lists all known jobs from the shared registry.
#[derive(Debug, Default, Clone, Copy)]
pub struct CapabilitiesJobList;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IJobListProtocol for CapabilitiesJobList {
    fn list_jobs(
        &self,
        registry: &dyn IJobRegistryProtocol,
    ) -> Result<Vec<JobListItemVO>, JobError> {
        // Reload the persisted ledger so jobs created/cancelled by other CLI
        // processes appear (SA-S4-006). No-op for a memory-only registry.
        let _control = if registry.is_persistent() {
            Some(crate::utility_job_persistence::lock_job_control()?)
        } else {
            None
        };
        registry.refresh()?;
        Ok(registry.list_items())
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesJobList {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
