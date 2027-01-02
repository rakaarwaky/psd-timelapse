//! Dependency wiring for the Job feature (AES702).
//!
//! Assembles the capabilities, the shared registry, the injected upstream
//! aggregates (scripting/animator/compositor), and the agent orchestrator into
//! one `IJobAggregate` surface. This is the only place the Job feature names
//! root containers (AES201 root scope); capabilities receive injected seams.

use std::sync::Arc;

use psd_animator::{AnimatorAggregate, AnimatorContainer};
use psd_compositor::{CompositorAggregate, CompositorContainer};
use psd_scripting::{ScriptingAggregate, ScriptingContainer};

use crate::agent_job_orchestrator::JobOrchestrator;
use crate::capabilities_job_cancel::CapabilitiesJobCancel;
use crate::capabilities_job_list::CapabilitiesJobList;
use crate::capabilities_job_prepare::CapabilitiesJobPrepare;
use crate::capabilities_job_registry::JobRegistry;
use crate::capabilities_job_render::CapabilitiesJobRender;
use crate::capabilities_job_run::CapabilitiesJobRun;
use crate::capabilities_job_status::CapabilitiesJobStatus;
use crate::contract_job_aggregate::IJobAggregate;
use crate::taxonomy_job_event::JobEvent;
use crate::taxonomy_job_vo::JobConfigVO;
use crate::utility_job_persistence as persistence;

/// Build the Job orchestrator with every default capability wired.
///
/// Loads previously persisted job records from the XDG data dir (reconciling
/// stale `Running` records whose owner died) so that job IDs created in a prior
/// CLI invocation remain queryable and crash recovery applies (BE-S3-006).
#[must_use]
pub fn build_job_orchestrator(config: JobConfigVO) -> JobOrchestrator {
    let registry_path = persistence::job_registry_path();
    let records = persistence::reload_reconciled(&registry_path).unwrap_or_else(|err| {
        tracing::error!("job registry reload failed, falling back to plain load: {err}");
        persistence::load_jobs()
    });
    let registry = Arc::new(JobRegistry::from_records(records).with_persisted_path(registry_path));

    // Wire the upstream pipeline once and inject it into the prepare seam so
    // capabilities never construct containers themselves (ARCH-S1-002).
    let scripting: Arc<dyn ScriptingAggregate> =
        Arc::new(ScriptingContainer::new().into_orchestrator());
    let animator: Arc<dyn AnimatorAggregate> =
        Arc::new(AnimatorContainer::new().into_orchestrator());
    let deps =
        CompositorContainer::new().into_dependencies(Arc::clone(&scripting), Arc::clone(&animator));
    let compositor: Arc<dyn CompositorAggregate> = Arc::new(
        psd_compositor::agent_compositor_orchestrator::CompositorOrchestrator::new(
            deps.capability.clone(),
            &deps,
        ),
    );
    let prepare = Arc::new(CapabilitiesJobPrepare::new(scripting, compositor));

    let event_sink: crate::contract_job_protocol::JobEventSink =
        Arc::new(|event: JobEvent| tracing::info!(?event, "job domain event"));

    JobOrchestrator::new(
        Arc::new(CapabilitiesJobRun::new()),
        Arc::new(CapabilitiesJobList::new()),
        Arc::new(CapabilitiesJobStatus::new()),
        Arc::new(CapabilitiesJobCancel::new()),
        Arc::new(CapabilitiesJobRender::with_config(&config).with_persistence(true)),
        registry,
        config,
    )
    .with_prepare(prepare)
    .with_event_sink(event_sink)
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
