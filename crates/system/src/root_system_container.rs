//! Composition root for the local P0 System controller.
//!
//! Wires System capabilities into `SystemOrchestrator` and provides the
//! EffectCraft-backed pipeline as the default end-to-end job executor.

use std::sync::Arc;

use psd_compositor::root_compositor_container::CompositorContainer;
use psd_shared::taxonomy_common_vo::FilePath;

use crate::agent_system_orchestrator::SystemOrchestrator;
use crate::capabilities_system_configuration::CapabilitiesSystemConfiguration;
use crate::capabilities_system_effectcraft_pipeline::CapabilitiesSystemEffectcraftPipeline;
use crate::capabilities_system_evidence::CapabilitiesSystemEvidence;
use crate::capabilities_system_logging::CapabilitiesSystemLogging;
use crate::capabilities_system_progress::CapabilitiesSystemProgress;
use crate::capabilities_system_workspace::CapabilitiesSystemWorkspace;
use crate::contract_system_aggregate::ISystemAggregate;
use crate::contract_system_protocol::{
    ISystemConfigurationProtocol, ISystemEvidenceProtocol, ISystemLoggingProtocol,
    ISystemPipelineProtocol, ISystemProgressProtocol, ISystemWorkspaceProtocol,
};
use crate::taxonomy_system_vo::SystemStageTimeouts;

/// Optional dependency overrides for constructing a [`SystemContainer`].
#[derive(Default)]
pub struct SystemContainerOverrides {
    /// Optional explicit configuration file path.
    pub config_path: Option<FilePath>,
    /// Override configuration capability.
    pub configuration: Option<Arc<dyn ISystemConfigurationProtocol>>,
    /// Override workspace capability.
    pub workspace: Option<Arc<dyn ISystemWorkspaceProtocol>>,
    /// Override progress capability.
    pub progress: Option<Arc<dyn ISystemProgressProtocol>>,
    /// Override logging capability.
    pub logging: Option<Arc<dyn ISystemLoggingProtocol>>,
    /// Override evidence capability.
    pub evidence: Option<Arc<dyn ISystemEvidenceProtocol>>,
    /// Override pipeline capability.
    pub pipeline: Option<Arc<dyn ISystemPipelineProtocol>>,
    /// Optional default raster backend (`"cpu"`, `"gpu"`, `"auto"`).
    pub raster_backend: Option<String>,
    /// Optional stage timeouts override.
    pub stage_timeouts: Option<SystemStageTimeouts>,
}

/// Wire the local System controller and its 6 P0 subsystem protocols.
pub struct SystemContainer {
    /// Typed configuration capability.
    pub configuration: Arc<dyn ISystemConfigurationProtocol>,
    /// Local workspace capability.
    pub workspace: Arc<dyn ISystemWorkspaceProtocol>,
    /// Monotonic progress capability.
    pub progress: Arc<dyn ISystemProgressProtocol>,
    /// Rotating app logging capability.
    pub logging: Arc<dyn ISystemLoggingProtocol>,
    /// Structured JSONL evidence capability.
    pub evidence: Arc<dyn ISystemEvidenceProtocol>,
    /// Pipeline adapter (EffectCraft by default).
    pub pipeline: Arc<dyn ISystemPipelineProtocol>,
    /// Concrete `SystemOrchestrator` aggregate.
    pub orchestrator: Arc<SystemOrchestrator>,
}

impl Default for SystemContainer {
    fn default() -> Self {
        Self::new(SystemContainerOverrides::default())
    }
}

impl SystemContainer {
    /// Construct a `SystemContainer` with optional capability overrides.
    #[must_use]
    pub fn new(overrides: SystemContainerOverrides) -> Self {
        let configuration: Arc<dyn ISystemConfigurationProtocol> =
            overrides.configuration.unwrap_or_else(|| {
                Arc::new(CapabilitiesSystemConfiguration::new(overrides.config_path))
            });
        let workspace: Arc<dyn ISystemWorkspaceProtocol> = overrides
            .workspace
            .unwrap_or_else(|| Arc::new(CapabilitiesSystemWorkspace::new()));
        let progress: Arc<dyn ISystemProgressProtocol> = overrides
            .progress
            .unwrap_or_else(|| Arc::new(CapabilitiesSystemProgress::new()));
        let logging: Arc<dyn ISystemLoggingProtocol> = overrides
            .logging
            .unwrap_or_else(|| Arc::new(CapabilitiesSystemLogging::default()));
        let evidence: Arc<dyn ISystemEvidenceProtocol> = overrides
            .evidence
            .unwrap_or_else(|| Arc::new(CapabilitiesSystemEvidence::new(Arc::clone(&logging))));
        let pipeline: Arc<dyn ISystemPipelineProtocol> = overrides.pipeline.unwrap_or_else(|| {
            let compositor = CompositorContainer::new();
            Arc::new(CapabilitiesSystemEffectcraftPipeline::new(
                Arc::clone(compositor.effectcraft_setup()),
                Arc::clone(compositor.effectcraft_importer()),
                Arc::clone(compositor.effectcraft_timeline()),
                Arc::clone(compositor.effectcraft_keyframe()),
                Arc::clone(compositor.effectcraft_camera()),
            ))
        });

        let orchestrator = Arc::new(SystemOrchestrator::new(
            Arc::clone(&configuration),
            Arc::clone(&workspace),
            Arc::clone(&progress),
            Arc::clone(&evidence),
            Arc::clone(&pipeline),
            Arc::clone(&logging),
            overrides.stage_timeouts,
        ));

        Self {
            configuration,
            workspace,
            progress,
            logging,
            evidence,
            pipeline,
            orchestrator,
        }
    }

    /// Return the `ISystemAggregate` trait object.
    #[must_use]
    pub fn aggregate(&self) -> Arc<dyn ISystemAggregate> {
        Arc::clone(&self.orchestrator) as Arc<dyn ISystemAggregate>
    }
}

/// Build the System feature `SystemOrchestrator` with default capabilities.
#[must_use]
pub fn build_system_orchestrator(
    config_path: Option<FilePath>,
    _raster_backend: Option<&str>,
) -> SystemOrchestrator {
    let container = SystemContainer::new(SystemContainerOverrides {
        config_path,
        ..SystemContainerOverrides::default()
    });
    Arc::try_unwrap(container.orchestrator).unwrap_or_else(|arc| (*arc).clone())
}
