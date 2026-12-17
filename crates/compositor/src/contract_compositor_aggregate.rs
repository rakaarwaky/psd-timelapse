//! Public aggregate contract for the Compositor pipeline.
//!
//! AES402: exactly one public `execute` entry point over the feature. The
//! per-stage verbs live on the `ICompositorProtocol` seam
//! (`contract_compositor_protocol.rs`); the concrete orchestrator's `execute`
//! dispatches on the request operation enum and delegates to its own
//! capability implementation.

use std::sync::Arc;

use crate::contract_compositor_protocol::IRasterizerProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{CompositorRequestVO, CompositorResponseVO};

/// Single entry point over the Compositor feature.
pub trait CompositorAggregate: Send + Sync {
    /// Run one requested Compositor verb and return its response envelope.
    fn execute(
        &self,
        request: CompositorRequestVO,
    ) -> Result<CompositorResponseVO, CompositorDomainError>;
}

/// Dependencies bundle the composition root assembles into an orchestrator
/// (mirrors the Python `CompositorDependencies` dataclass).
pub struct CompositorDependencies {
    /// Scripting aggregate (manifest generation).
    pub scripting: Arc<dyn psd_scripting::contract_scripting_aggregate::ScriptingAggregate>,
    /// Animator aggregate (keyframe generation).
    pub animator: Arc<dyn psd_animator::contract_animator_aggregate::AnimatorAggregate>,
    /// Canvas mapping capability.
    pub canvas_mapping: Arc<dyn crate::contract_compositor_protocol::ICanvasMappingProtocol>,
    /// Interaction UI capability.
    pub interaction_ui: Arc<dyn crate::contract_compositor_protocol::IInteractionUIProtocol>,
    /// Design mockup capability.
    pub design_mockup: Arc<dyn crate::contract_compositor_protocol::IDesignMockupProtocol>,
    /// Camera projection capability.
    pub camera_projection: Arc<dyn crate::contract_compositor_protocol::ICameraProjectionProtocol>,
    /// Run planning capability.
    pub run_planning: Arc<dyn crate::contract_compositor_protocol::ICompositorRunPlanningProtocol>,
    /// Scene assembly capability.
    pub scene_assembly:
        Arc<dyn crate::contract_compositor_protocol::ICompositorSceneAssemblyProtocol>,
    /// Frame composition capability.
    pub frame_composition:
        Arc<dyn crate::contract_compositor_protocol::ICompositorFrameCompositionProtocol>,
    /// Digest-cache seam.
    pub surface_digest: Arc<dyn crate::contract_compositor_protocol::ISurfaceDigestProtocol>,
    /// CPU rasterizer implementation (§5 step 2).
    pub rasterizer: Arc<dyn IRasterizerProtocol>,
    /// EffectCraft composition setup capability.
    pub effectcraft_setup:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftSetupProtocol>,
    /// EffectCraft media importer capability.
    pub effectcraft_importer:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftImporterProtocol>,
    /// EffectCraft timeline capability.
    pub effectcraft_timeline:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftTimelineProtocol>,
    /// EffectCraft keyframe capability.
    pub effectcraft_keyframe:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftKeyframeProtocol>,
    /// EffectCraft camera capability.
    pub effectcraft_camera:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftCameraProtocol>,
    /// EffectCraft render runner.
    pub effectcraft_runner:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftRunnerProtocol>,
}
