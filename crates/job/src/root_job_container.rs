//! Dependency wiring for the Job feature (AES702).
//!
//! Assembles the five capabilities, the shared registry, and the agent
//! orchestrator into one `IJobAggregate` surface.

use std::sync::Arc;

use crate::agent_job_orchestrator::JobOrchestrator;
use crate::capabilities_job_cancel::CapabilitiesJobCancel;
use crate::capabilities_job_list::CapabilitiesJobList;
use crate::capabilities_job_registry::JobRegistry;
use crate::capabilities_job_render::CapabilitiesJobRender;
use crate::capabilities_job_run::CapabilitiesJobRun;
use crate::capabilities_job_status::CapabilitiesJobStatus;
use crate::contract_job_aggregate::IJobAggregate;
use crate::taxonomy_job_vo::JobConfigVO;
use crate::utility_job_persistence as persistence;

/// Build the Job orchestrator with every default capability wired.
///
/// Loads previously persisted job records from the XDG data dir so that
/// job IDs created in a prior CLI invocation remain queryable.
#[must_use]
pub fn build_job_orchestrator(config: JobConfigVO) -> JobOrchestrator {
    let registry = Arc::new(JobRegistry::from_records(persistence::load_jobs()));
    JobOrchestrator::new(
        Arc::new(CapabilitiesJobRun::new()),
        Arc::new(CapabilitiesJobList::new()),
        Arc::new(CapabilitiesJobStatus::new()),
        Arc::new(CapabilitiesJobCancel::new()),
        Arc::new(CapabilitiesJobRender::with_config(&config).with_persistence(true)),
        registry,
        config,
    )
}

/// Own the concrete dependencies for the Job feature.
pub struct JobContainer {
    orchestrator: Arc<dyn IJobAggregate>,
}

impl JobContainer {
    /// Wire the default production Job capabilities into one aggregate.
    #[must_use]
    pub fn new() -> Self {
        Self {
            orchestrator: Arc::new(build_job_orchestrator(JobConfigVO::default())),
        }
    }

    /// Return the wired `IJobAggregate` surface.
    #[must_use]
    pub fn orchestrator(&self) -> Arc<dyn IJobAggregate> {
        self.orchestrator.clone()
    }
}

impl Default for JobContainer {
    fn default() -> Self {
        Self::new()
    }
}
