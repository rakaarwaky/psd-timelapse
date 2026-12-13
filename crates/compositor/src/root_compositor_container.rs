//! Composition root for the Compositor feature (AES702).
//!
//! Wires `ScriptingAggregate`, `AnimatorAggregate`, all Compositor capabilities,
//! `CapabilitiesSoftwareRasterizer` (behind `IRasterizerProtocol`, §5 step 2),
//! `NoopSurfaceDigestProtocol` (behind `ISurfaceDigestProtocol`, §5 step 4), and
//! `CompositorOrchestrator`.

use std::sync::Arc;

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_animator::root_animator_container::build_animator_orchestrator;
use psd_scripting::capabilities_craft_psd_adapter::CapabilitiesCraftPsdAdapter;
use psd_scripting::capabilities_layer_classifier::CapabilitiesLayerClassifier;
use psd_scripting::capabilities_scripting_manifest_writer::CapabilitiesScriptingManifestWriter;
use psd_scripting::capabilities_timeline_calculator::CapabilitiesTimelineCalculator;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::root_scripting_container::build_scripting_orchestrator;
use psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config;

use crate::agent_compositor_orchestrator::CompositorOrchestrator;
use crate::capabilities_camera_projection::CapabilitiesCameraProjection;
use crate::capabilities_canvas_mapping::CapabilitiesCanvasMapping;
use crate::capabilities_compositor_frame_composition::CapabilitiesCompositorFrameComposition;
use crate::capabilities_compositor_run_planning::CapabilitiesCompositorRunPlanning;
use crate::capabilities_compositor_runner::CompositorCapability;
use crate::capabilities_compositor_scene_assembly::CapabilitiesCompositorSceneAssembly;
use crate::capabilities_design_mockup::CapabilitiesDesignMockup;
use crate::capabilities_interaction_ui::CapabilitiesInteractionUI;
use crate::capabilities_software_rasterizer::CapabilitiesSoftwareRasterizer;
use crate::contract_compositor_aggregate::{CompositorAggregate, CompositorDependencies};
use crate::contract_compositor_protocol::{
    ICameraProjectionProtocol, ICanvasMappingProtocol, ICompositorFrameCompositionProtocol,
    ICompositorProtocol, ICompositorRunPlanningProtocol, ICompositorSceneAssemblyProtocol,
    IDesignMockupProtocol, IInteractionUIProtocol, IRasterizerProtocol, ISurfaceDigestProtocol,
    NoopSurfaceDigestProtocol,
};

/// Build a [`CompositorOrchestrator`] from a wired [`CompositorDependencies`]
/// bundle and configuration.
#[must_use]
pub fn build_compositor_orchestrator(
    dependencies: &CompositorDependencies,
    config: PsdToMp4Config,
) -> CompositorOrchestrator {
    let capability: Arc<dyn ICompositorProtocol> = Arc::new(CompositorCapability::new(
        Arc::clone(&dependencies.scripting),
        Arc::clone(&dependencies.animator),
        Arc::clone(&dependencies.run_planning),
        Arc::clone(&dependencies.scene_assembly),
        Arc::clone(&dependencies.frame_composition),
        Arc::clone(&dependencies.surface_digest),
        config,
    ));
    CompositorOrchestrator::new(capability, dependencies)
}

/// Own the concrete dependencies for the Compositor feature.
pub struct CompositorContainer {
    scripting: Arc<dyn ScriptingAggregate>,
    animator: Arc<dyn AnimatorAggregate>,
    canvas_mapping: Arc<dyn ICanvasMappingProtocol>,
    interaction_ui: Arc<dyn IInteractionUIProtocol>,
    design_mockup: Arc<dyn IDesignMockupProtocol>,
    camera_projection: Arc<dyn ICameraProjectionProtocol>,
    run_planning: Arc<dyn ICompositorRunPlanningProtocol>,
    scene_assembly: Arc<dyn ICompositorSceneAssemblyProtocol>,
    frame_composition: Arc<dyn ICompositorFrameCompositionProtocol>,
    surface_digest: Arc<dyn ISurfaceDigestProtocol>,
    rasterizer: Arc<dyn IRasterizerProtocol>,
    orchestrator: Arc<CompositorOrchestrator>,
}

impl CompositorContainer {
    /// Wire the default production Compositor capabilities and upstream
    /// aggregates into one [`CompositorOrchestrator`].
    #[must_use]
    pub fn new(
        scripting: Option<Arc<dyn ScriptingAggregate>>,
        animator: Option<Arc<dyn AnimatorAggregate>>,
        config: Option<PsdToMp4Config>,
    ) -> Self {
        Self::with_surface_digest(
            scripting,
            animator,
            Arc::new(NoopSurfaceDigestProtocol),
            config.unwrap_or_default(),
        )
    }

    /// Wire the default production Compositor capabilities with a custom configuration.
    #[must_use]
    pub fn with_config(config: PsdToMp4Config) -> Self {
        Self::new(None, None, Some(config))
    }

    /// Wire with an explicit [`ISurfaceDigestProtocol`] implementation (used by
    /// `system` / `render` when the GPU surface manager memo is active).
    #[must_use]
    pub fn with_surface_digest(
        scripting: Option<Arc<dyn ScriptingAggregate>>,
        animator: Option<Arc<dyn AnimatorAggregate>>,
        surface_digest: Arc<dyn ISurfaceDigestProtocol>,
        config: PsdToMp4Config,
    ) -> Self {
        let scripting: Arc<dyn ScriptingAggregate> = scripting.unwrap_or_else(|| {
            Arc::new(build_scripting_orchestrator(
                Arc::new(CapabilitiesCraftPsdAdapter::new()),
                Arc::new(CapabilitiesLayerClassifier::new()),
                Arc::new(CapabilitiesTimelineCalculator::new()),
                Arc::new(CapabilitiesScriptingManifestWriter::new()),
            ))
        });
        let animator: Arc<dyn AnimatorAggregate> =
            animator.unwrap_or_else(|| Arc::new(build_animator_orchestrator(None, None, None)));
        let canvas_mapping: Arc<dyn ICanvasMappingProtocol> =
            Arc::new(CapabilitiesCanvasMapping::new());
        let camera_projection: Arc<dyn ICameraProjectionProtocol> =
            Arc::new(CapabilitiesCameraProjection::new());
        let interaction_ui: Arc<dyn IInteractionUIProtocol> =
            Arc::new(CapabilitiesInteractionUI::new());
        let design_mockup: Arc<dyn IDesignMockupProtocol> =
            Arc::new(CapabilitiesDesignMockup::new());
        let run_planning: Arc<dyn ICompositorRunPlanningProtocol> =
            Arc::new(CapabilitiesCompositorRunPlanning::new());
        let scene_assembly: Arc<dyn ICompositorSceneAssemblyProtocol> =
            Arc::new(CapabilitiesCompositorSceneAssembly::new(
                Arc::clone(&design_mockup),
                Arc::clone(&canvas_mapping),
            ));
        let frame_composition: Arc<dyn ICompositorFrameCompositionProtocol> =
            Arc::new(CapabilitiesCompositorFrameComposition::new(
                Arc::clone(&interaction_ui),
                Arc::clone(&design_mockup),
                Arc::clone(&camera_projection),
            ));
        let rasterizer: Arc<dyn IRasterizerProtocol> =
            Arc::new(CapabilitiesSoftwareRasterizer::new());

        let dependencies = CompositorDependencies {
            scripting: Arc::clone(&scripting),
            animator: Arc::clone(&animator),
            canvas_mapping: Arc::clone(&canvas_mapping),
            interaction_ui: Arc::clone(&interaction_ui),
            design_mockup: Arc::clone(&design_mockup),
            camera_projection: Arc::clone(&camera_projection),
            run_planning: Arc::clone(&run_planning),
            scene_assembly: Arc::clone(&scene_assembly),
            frame_composition: Arc::clone(&frame_composition),
            surface_digest: Arc::clone(&surface_digest),
            rasterizer: Arc::clone(&rasterizer),
        };
        let orchestrator = Arc::new(build_compositor_orchestrator(&dependencies, config));

        Self {
            scripting,
            animator,
            canvas_mapping,
            interaction_ui,
            design_mockup,
            camera_projection,
            run_planning,
            scene_assembly,
            frame_composition,
            surface_digest,
            rasterizer,
            orchestrator,
        }
    }

    /// Return the injected Scripting aggregate.
    #[must_use]
    pub fn scripting(&self) -> &Arc<dyn ScriptingAggregate> {
        &self.scripting
    }

    /// Return the injected Animator aggregate.
    #[must_use]
    pub fn animator(&self) -> &Arc<dyn AnimatorAggregate> {
        &self.animator
    }

    /// Return the canvas-mapping capability.
    #[must_use]
    pub fn canvas_mapping(&self) -> &Arc<dyn ICanvasMappingProtocol> {
        &self.canvas_mapping
    }

    /// Return the interaction-UI capability.
    #[must_use]
    pub fn interaction_ui(&self) -> &Arc<dyn IInteractionUIProtocol> {
        &self.interaction_ui
    }

    /// Return the design-mockup capability.
    #[must_use]
    pub fn design_mockup(&self) -> &Arc<dyn IDesignMockupProtocol> {
        &self.design_mockup
    }

    /// Return the camera-projection capability.
    #[must_use]
    pub fn camera_projection(&self) -> &Arc<dyn ICameraProjectionProtocol> {
        &self.camera_projection
    }

    /// Return the manifest run-planning capability.
    #[must_use]
    pub fn run_planning(&self) -> &Arc<dyn ICompositorRunPlanningProtocol> {
        &self.run_planning
    }

    /// Return the static scene-assembly capability.
    #[must_use]
    pub fn scene_assembly(&self) -> &Arc<dyn ICompositorSceneAssemblyProtocol> {
        &self.scene_assembly
    }

    /// Return the per-frame composition capability.
    #[must_use]
    pub fn frame_composition(&self) -> &Arc<dyn ICompositorFrameCompositionProtocol> {
        &self.frame_composition
    }

    /// Return the surface-digest seam.
    #[must_use]
    pub fn surface_digest(&self) -> &Arc<dyn ISurfaceDigestProtocol> {
        &self.surface_digest
    }

    /// Return the CPU software rasterizer capability (`IRasterizerProtocol`).
    #[must_use]
    pub fn rasterizer(&self) -> &Arc<dyn IRasterizerProtocol> {
        &self.rasterizer
    }

    /// Return the Compositor aggregate (`CompositorOrchestrator`).
    #[must_use]
    pub fn orchestrator(&self) -> Arc<dyn CompositorAggregate> {
        Arc::clone(&self.orchestrator) as Arc<dyn CompositorAggregate>
    }

    /// Return the concrete `CompositorOrchestrator` instance.
    #[must_use]
    pub fn concrete_orchestrator(&self) -> &Arc<CompositorOrchestrator> {
        &self.orchestrator
    }
}

impl Default for CompositorContainer {
    fn default() -> Self {
        Self::new(None, None, None)
    }
}
