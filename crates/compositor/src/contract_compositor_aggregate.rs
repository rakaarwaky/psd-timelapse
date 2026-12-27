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
/// `effectcraft_session` and the brush/drag keyframe seams are intentionally
/// absent: the session is a per-run object owned by `CompositorCapability`
/// (PR5, wired via `CompositorContainer::with_aggregates()` / `with_session`);
/// brush/drag keyframe seams join the bundle in a follow-up.
pub struct CompositorDependencies {
    /// Capability seam for the legacy Compositor aggregate.
    pub capability: Arc<dyn ICompositorProtocol>,
    /// EffectCraft composition setup capability.
    pub effectcraft_setup:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftSetupProtocol>,
    /// EffectCraft media importer capability.
    pub effectcraft_importer:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftImporterProtocol>,
    /// EffectCraft timeline capability.
    pub effectcraft_timeline:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftTimelineProtocol>,
    /// EffectCraft camera capability.
    pub effectcraft_camera:
        Arc<dyn crate::contract_compositor_protocol::ICompositorEffectcraftCameraProtocol>,
}
