//! Composition root for the local P0 System controller.
//!
//! Wires all 6 `ISystem*Protocol` capabilities into `SystemOrchestrator`
//! (`agent_system_orchestrator.rs`) and defers `CompositorContainer` +
//! `RenderContainer` construction until a render actually reaches the pipeline,
//! keeping state-only command paths (`load_config`, `get_state`, `init_workspace`,
//! `list_runs`) GPU-free.

use std::sync::{Arc, Mutex};

use psd_compositor::root_compositor_container::CompositorContainer;
use psd_render::root_render_container::RenderContainer;
use psd_shared::taxonomy_common_vo::{FilePath, Uuid};
use psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config;

use crate::agent_system_orchestrator::SystemOrchestrator;
use crate::capabilities_system_configuration::CapabilitiesSystemConfiguration;
use crate::capabilities_system_evidence::CapabilitiesSystemEvidence;
use crate::capabilities_system_logging::CapabilitiesSystemLogging;
use crate::capabilities_system_pipeline::CapabilitiesSystemPipeline;
use crate::capabilities_system_progress::CapabilitiesSystemProgress;
use crate::capabilities_system_workspace::CapabilitiesSystemWorkspace;
use crate::contract_system_aggregate::ISystemAggregate;
use crate::contract_system_protocol::{
    ISystemConfigurationProtocol, ISystemEvidenceProtocol, ISystemLoggingProtocol,
    ISystemPipelineProtocol, ISystemProgressProtocol, ISystemWorkspaceProtocol,
    PipelineProgressCallback,
};
use crate::taxonomy_system_error::SystemDomainError;
use crate::taxonomy_system_vo::{
    RenderRequestVO, SystemPipelineResultVO, SystemStageTimeouts, ToggleVO,
};

type BuiltPipeline = (Option<String>, Arc<dyn ISystemPipelineProtocol>);

struct DeferredPipeline {
    configuration: Arc<dyn ISystemConfigurationProtocol>,
    default_backend: Option<String>,
    built: Mutex<Option<BuiltPipeline>>,
}

impl DeferredPipeline {
    fn new(
        configuration: Arc<dyn ISystemConfigurationProtocol>,
        default_backend: Option<String>,
    ) -> Self {
        Self {
            configuration,
            default_backend,
            built: Mutex::new(None),
        }
    }

    fn resolve(
        &self,
        raster_backend: Option<&str>,
    ) -> Result<Arc<dyn ISystemPipelineProtocol>, SystemDomainError> {
        let effective_backend = raster_backend
            .map(ToOwned::to_owned)
            .or_else(|| self.default_backend.clone());
        let mut guard = match self.built.lock() {
            Ok(g) => g,
            Err(poisoned) => poisoned.into_inner(),
        };
        if let Some((prev_backend, existing)) = &*guard
            && prev_backend == &effective_backend
        {
            return Ok(Arc::clone(existing));
        }

        let config = self.configuration.load()?;
        let render_config = PsdToMp4Config {
            width: config.output_size.width,
            height: config.output_size.height,
            preset: config.preset.value,
            ..PsdToMp4Config::default()
        };
        let compositor = CompositorContainer::with_config(render_config.clone());
        let renderer = RenderContainer::new("ffmpeg", effective_backend.as_deref());
        let built: Arc<dyn ISystemPipelineProtocol> = Arc::new(CapabilitiesSystemPipeline::new(
            compositor.orchestrator(),
            renderer.aggregate(),
            render_config,
        ));
        *guard = Some((effective_backend, Arc::clone(&built)));
        Ok(built)
    }
}

impl ISystemPipelineProtocol for DeferredPipeline {
    fn active(&self) -> bool {
        let guard = match self.built.lock() {
            Ok(g) => g,
            Err(poisoned) => poisoned.into_inner(),
        };
        guard.as_ref().is_some_and(|(_, p)| p.active())
    }

    fn render(
        &self,
        run_id: Uuid,
        request: &RenderRequestVO,
        progress_callback: PipelineProgressCallback,
    ) -> Result<SystemPipelineResultVO, SystemDomainError> {
        let pipeline = self.resolve(request.raster_backend.as_deref())?;
        pipeline.render(run_id, request, progress_callback)
    }

    fn cancel(&self) -> ToggleVO {
        let guard = match self.built.lock() {
            Ok(g) => g,
            Err(poisoned) => poisoned.into_inner(),
        };
        match &*guard {
            Some((_, p)) => p.cancel(),
            None => ToggleVO::new(false),
        }
    }
}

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
    /// Compositor + Render pipeline adapter (deferred by default).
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
            Arc::new(DeferredPipeline::new(
                Arc::clone(&configuration),
                overrides.raster_backend,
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
    raster_backend: Option<&str>,
) -> Arc<SystemOrchestrator> {
    SystemContainer::new(SystemContainerOverrides {
        config_path,
        raster_backend: raster_backend.map(ToOwned::to_owned),
        ..SystemContainerOverrides::default()
    })
    .orchestrator
}
