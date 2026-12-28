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
