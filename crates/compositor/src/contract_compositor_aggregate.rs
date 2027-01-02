//! Public aggregate contract for the Compositor pipeline.
//!
//! AES402: exactly one public `execute` entry point over the feature. The
//! per-stage verbs live on the `ICompositorProtocol` seam
//! (`contract_compositor_protocol.rs`); the concrete orchestrator's `execute`
//! dispatches on the request operation enum and delegates to its own
//! capability implementation.

use std::sync::Arc;

use crate::contract_compositor_protocol::ICompositorProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_request::CompositorRequestVO;
use crate::taxonomy_compositor_response::CompositorResponseVO;

/// Single entry point over the Compositor feature.
pub trait CompositorAggregate: Send + Sync {
    /// Run one requested Compositor verb and return its response envelope.
    fn execute(
        &self,
        request: CompositorRequestVO,
    ) -> Result<CompositorResponseVO, CompositorDomainError>;
}

/// Dependencies bundle the composition root assembles into an orchestrator.
///
/// The `capability` seam owns the per-run `EffectcraftSession`; camera and
/// mask-reveal run through that session, so they do not join the bundle.
pub struct CompositorDependencies {
    /// Capability seam for the Compositor aggregate.
    pub capability: Arc<dyn ICompositorProtocol>,
}

/// Parameters for constructing the `CompositorCapability`.
///
/// DI bundle living in the contract layer (not taxonomy) because its fields
/// are `Arc<dyn …Aggregate>` / `Arc<dyn …Protocol>` contract trait objects
/// (ARCH-S1-004 / AES401). The composition root supplies every seam, including
/// the session-drive capability, so the runner never instantiates a sibling
/// capability inline (ARCH-S1-003).
pub struct CompositorCapabilityParams {
    /// Upstream scripting aggregate.
    pub scripting: Arc<dyn psd_scripting::contract_scripting_aggregate::ScriptingAggregate>,
    /// Upstream animator aggregate.
    pub animator: Arc<dyn psd_animator::contract_animator_aggregate::AnimatorAggregate>,
    /// EffectCraft camera protocol.
    pub ec_camera:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftCameraProtocol>,
    /// EffectCraft mask reveal protocol.
    pub ec_mask_reveal:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftMaskRevealProtocol>,
    /// EffectCraft drag-manifest apply protocol.
    pub ec_drag_apply:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftDragApplyProtocol>,
    /// EffectCraft brush-manifest apply protocol.
    pub ec_brush_apply:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftBrushApplyProtocol>,
    /// EffectCraft session-drive protocol (injected by the composition root).
    pub session_drive:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftSessionDriveProtocol>,
}
