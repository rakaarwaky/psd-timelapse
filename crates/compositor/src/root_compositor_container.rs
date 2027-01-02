//! Composition root for the Compositor feature (AES702).
//!
//! Wires the EffectCraft camera + mask-reveal capability implementations and
//! the persistent `EffectcraftSession` into one `CompositorOrchestrator`.
//! The runner drives the full EffectCraft preparation pipeline over the
//! persistent session; camera and mask-reveal are the per-stage seams it
//! delegates to.

use std::sync::Arc;

use crate::agent_compositor_orchestrator::CompositorOrchestrator;
use crate::capabilities_compositor_camera::CapabilitiesCompositorEffectcraftCamera;
use crate::capabilities_compositor_effectcraft_brush_apply::CapabilitiesCompositorEffectcraftBrushApply;
use crate::capabilities_compositor_effectcraft_drag_apply::CapabilitiesCompositorEffectcraftDragApply;
use crate::capabilities_compositor_effectcraft_mcp_transport::McpStdioTransport;
use crate::capabilities_compositor_effectcraft_session::EffectcraftSession;
use crate::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
use crate::capabilities_compositor_runner::CompositorCapability;
use crate::capabilities_compositor_session_drive::CapabilitiesCompositorEffectcraftSessionDrive;
use crate::contract_compositor_aggregate::{
    CompositorAggregate, CompositorCapabilityParams, CompositorDependencies,
};
use crate::contract_compositor_protocol::{
    ICompositorEffectcraftBrushApplyProtocol, ICompositorEffectcraftCameraProtocol,
    ICompositorEffectcraftDragApplyProtocol, ICompositorEffectcraftMaskRevealProtocol,
    ICompositorEffectcraftSessionDriveProtocol,
};

/// Owns the concrete EffectCraft compositor dependencies.
pub struct CompositorContainer {
    effectcraft_camera: Arc<dyn ICompositorEffectcraftCameraProtocol>,
    effectcraft_mask_reveal: Arc<dyn ICompositorEffectcraftMaskRevealProtocol>,
    effectcraft_drag_apply: Arc<dyn ICompositorEffectcraftDragApplyProtocol>,
    effectcraft_brush_apply: Arc<dyn ICompositorEffectcraftBrushApplyProtocol>,
    effectcraft_session: EffectcraftSession,
    orchestrator: Option<Arc<dyn CompositorAggregate>>,
}

impl CompositorContainer {
    /// Wire the default EffectCraft compositor capabilities.
    #[must_use]
    pub fn new() -> Self {
        Self {
            effectcraft_camera: Arc::new(CapabilitiesCompositorEffectcraftCamera::new()),
            effectcraft_mask_reveal: Arc::new(CapabilitiesCompositorEffectcraftMaskReveal::new()),
            effectcraft_drag_apply: Arc::new(CapabilitiesCompositorEffectcraftDragApply::new()),
            effectcraft_brush_apply: Arc::new(CapabilitiesCompositorEffectcraftBrushApply::new()),
            effectcraft_session: EffectcraftSession::new(Box::new(McpStdioTransport::new())),
            orchestrator: None,
        }
    }

    /// Return the wired orchestrator, or `None` when the upstream scripting
    /// and animator aggregates have not been injected.
    #[must_use]
    pub fn orchestrator(&self) -> Option<&Arc<dyn CompositorAggregate>> {
        self.orchestrator.as_ref()
    }

    /// Swap in a `Fake`-transport EffectCraft session so the persistent
    /// preparation path runs in-memory with no `effectcraft-cli` on PATH.
    /// Call before `with_aggregates`; the session is moved into the wired
    /// `CompositorCapability`.
    #[cfg(any(test, feature = "fake"))]
    #[must_use]
    pub fn with_fake_transport(mut self) -> Self {
        self.effectcraft_session = EffectcraftSession::with_fake_transport()
            .with_mcp_transport(Box::new(McpStdioTransport::new()));
        self
    }

    /// Inject the upstream scripting and animator aggregates and build the
    /// wired `CompositorOrchestrator`. Must be called before `orchestrator()`
    /// returns a value.
    pub fn with_aggregates(
        mut self,
        scripting: Arc<dyn psd_scripting::contract_scripting_aggregate::ScriptingAggregate>,
        animator: Arc<dyn psd_animator::contract_animator_aggregate::AnimatorAggregate>,
    ) -> Self {
        let session = std::mem::take(&mut self.effectcraft_session);
        let deps = CompositorDependencies {
            capability: Arc::new(
                CompositorCapability::new(CompositorCapabilityParams {
                    scripting: Arc::clone(&scripting),
                    animator: Arc::clone(&animator),
                    ec_camera: Arc::clone(&self.effectcraft_camera),
                    ec_mask_reveal: Arc::clone(&self.effectcraft_mask_reveal),
                    ec_drag_apply: Arc::clone(&self.effectcraft_drag_apply),
                    ec_brush_apply: Arc::clone(&self.effectcraft_brush_apply),
                    session_drive: Arc::new(CapabilitiesCompositorEffectcraftSessionDrive::new())
                        as Arc<dyn ICompositorEffectcraftSessionDriveProtocol>,
                })
                .with_session(session),
            ),
        };
        self.orchestrator = Some(Arc::new(CompositorOrchestrator::new(
            deps.capability.clone(),
            &deps,
        )));
        self
    }

    /// Access the EffectCraft camera protocol.
    #[must_use]
    pub fn effectcraft_camera(&self) -> &Arc<dyn ICompositorEffectcraftCameraProtocol> {
        &self.effectcraft_camera
    }

    /// Access the EffectCraft mask-reveal protocol.
    #[must_use]
    pub fn effectcraft_mask_reveal(&self) -> &Arc<dyn ICompositorEffectcraftMaskRevealProtocol> {
        &self.effectcraft_mask_reveal
    }

    /// Access the persistent EffectCraft session used by the runner.
    #[must_use]
    pub fn effectcraft_session(&self) -> &EffectcraftSession {
        &self.effectcraft_session
    }

    /// Build a `CompositorDependencies` for direct injection by a composition
    /// root (the Job root wires its prepare seam this way) or by tests.
    ///
    /// Consumes the container (the wired session state is moved into the
    /// returned dependencies); call at most once.
    #[must_use]
    pub fn into_dependencies(
        mut self,
        scripting: Arc<dyn psd_scripting::contract_scripting_aggregate::ScriptingAggregate>,
        animator: Arc<dyn psd_animator::contract_animator_aggregate::AnimatorAggregate>,
    ) -> CompositorDependencies {
        let session = std::mem::take(&mut self.effectcraft_session);
        CompositorDependencies {
            capability: Arc::new(
                CompositorCapability::new(CompositorCapabilityParams {
                    scripting,
                    animator,
                    ec_camera: Arc::clone(&self.effectcraft_camera),
                    ec_mask_reveal: Arc::clone(&self.effectcraft_mask_reveal),
                    ec_drag_apply: Arc::clone(&self.effectcraft_drag_apply),
                    ec_brush_apply: Arc::clone(&self.effectcraft_brush_apply),
                    session_drive: Arc::new(CapabilitiesCompositorEffectcraftSessionDrive::new())
                        as Arc<dyn ICompositorEffectcraftSessionDriveProtocol>,
                })
                .with_session(session),
            ),
        }
    }
}

impl Default for CompositorContainer {
    fn default() -> Self {
        Self::new()
    }
}
