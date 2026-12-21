//! Composition root for the Compositor feature (AES702).
//!
//! Wires EffectCraft capability implementations and the runner capability
//! into one `CompositorOrchestrator`. The runner drives the full EffectCraft
//! pipeline; the individual EffectCraft capabilities are the per-stage seams
//! it delegates to.

use std::sync::Arc;

use crate::agent_compositor_orchestrator::CompositorOrchestrator;
use crate::capabilities_compositor_brush_keyframe::CapabilitiesCompositorEffectcraftBrushKeyframe;
use crate::capabilities_compositor_camera::CapabilitiesCompositorEffectcraftCamera;
use crate::capabilities_compositor_drag_keyframe::CapabilitiesCompositorEffectcraftDragKeyframe;
use crate::capabilities_compositor_effectcraft_session::EffectcraftSession;
use crate::capabilities_compositor_importer::CapabilitiesCompositorEffectcraftImporter;
use crate::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
use crate::capabilities_compositor_runner::CompositorCapability;
use crate::capabilities_compositor_setup::CapabilitiesCompositorEffectcraftSetup;
use crate::capabilities_compositor_timeline::CapabilitiesCompositorEffectcraftTimeline;
use crate::contract_compositor_aggregate::{CompositorAggregate, CompositorDependencies};
use crate::contract_compositor_protocol::{
    ICompositorEffectcraftBrushKeyframeProtocol, ICompositorEffectcraftCameraProtocol,
    ICompositorEffectcraftDragKeyframeProtocol, ICompositorEffectcraftImporterProtocol,
    ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSetupProtocol,
    ICompositorEffectcraftTimelineProtocol,
};

/// Own the concrete EffectCraft compositor dependencies.
pub struct CompositorContainer {
    effectcraft_setup: Arc<dyn ICompositorEffectcraftSetupProtocol>,
    effectcraft_importer: Arc<dyn ICompositorEffectcraftImporterProtocol>,
    effectcraft_timeline: Arc<dyn ICompositorEffectcraftTimelineProtocol>,
    effectcraft_camera: Arc<dyn ICompositorEffectcraftCameraProtocol>,
    effectcraft_mask_reveal: Arc<dyn ICompositorEffectcraftMaskRevealProtocol>,
    effectcraft_brush_keyframe: Arc<dyn ICompositorEffectcraftBrushKeyframeProtocol>,
    effectcraft_drag_keyframe: Arc<dyn ICompositorEffectcraftDragKeyframeProtocol>,
    effectcraft_session: EffectcraftSession,
    orchestrator: Option<Arc<dyn CompositorAggregate>>,
}

impl CompositorContainer {
    /// Wire the default EffectCraft compositor capabilities.
    #[must_use]
    pub fn new() -> Self {
        Self {
            effectcraft_setup: Arc::new(CapabilitiesCompositorEffectcraftSetup::new()),
            effectcraft_importer: Arc::new(CapabilitiesCompositorEffectcraftImporter::new()),
            effectcraft_timeline: Arc::new(CapabilitiesCompositorEffectcraftTimeline::new()),
            effectcraft_camera: Arc::new(CapabilitiesCompositorEffectcraftCamera::new()),
            effectcraft_mask_reveal: Arc::new(CapabilitiesCompositorEffectcraftMaskReveal::new()),
            effectcraft_brush_keyframe: Arc::new(
                CapabilitiesCompositorEffectcraftBrushKeyframe::new(),
            ),
            effectcraft_drag_keyframe: Arc::new(
                CapabilitiesCompositorEffectcraftDragKeyframe::new(),
            ),
            effectcraft_session: EffectcraftSession::default(),
            orchestrator: None,
        }
    }

    /// Swap in a `Fake`-transport EffectCraft session (plan `d77e51ff`
    /// PR6) so the persistent preparation path runs in-memory with no
    /// `effectcraft-cli` on PATH. Call before `with_aggregates`; the
    /// session is moved into the wired `CompositorCapability`.
    pub fn with_fake_transport(mut self) -> Self {
        self.effectcraft_session = EffectcraftSession::with_fake_transport();
        self
    }

    /// Return the wired orchestrator, or `None` when the upstream scripting
    /// and animator aggregates have not been injected.
    #[must_use]
    pub fn orchestrator(&self) -> Option<&Arc<dyn CompositorAggregate>> {
        self.orchestrator.as_ref()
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
                CompositorCapability::new(
                    crate::taxonomy_compositor_vo::CompositorCapabilityParams {
                        scripting: Arc::clone(&scripting),
                        animator: Arc::clone(&animator),
                        ec_setup: Arc::clone(&self.effectcraft_setup),
                        ec_importer: Arc::clone(&self.effectcraft_importer),
                        ec_timeline: Arc::clone(&self.effectcraft_timeline),
                        ec_camera: Arc::clone(&self.effectcraft_camera),
                        ec_brush: Arc::clone(&self.effectcraft_brush_keyframe),
                        ec_drag: Arc::clone(&self.effectcraft_drag_keyframe),
                        ec_mask_reveal: Arc::clone(&self.effectcraft_mask_reveal),
                    },
                )
                .with_session(session),
            ),
            effectcraft_setup: Arc::clone(&self.effectcraft_setup),
            effectcraft_importer: Arc::clone(&self.effectcraft_importer),
            effectcraft_timeline: Arc::clone(&self.effectcraft_timeline),
            effectcraft_camera: Arc::clone(&self.effectcraft_camera),
        };
        self.orchestrator = Some(Arc::new(CompositorOrchestrator::new(
            deps.capability.clone(),
            &deps,
        )));
        self
    }

    /// Return the EffectCraft setup capability.
    #[must_use]
    pub fn effectcraft_setup(&self) -> &Arc<dyn ICompositorEffectcraftSetupProtocol> {
        &self.effectcraft_setup
    }

    /// Return the EffectCraft media importer capability.
    #[must_use]
    pub fn effectcraft_importer(&self) -> &Arc<dyn ICompositorEffectcraftImporterProtocol> {
        &self.effectcraft_importer
    }

    /// Return the EffectCraft timeline capability.
    #[must_use]
    pub fn effectcraft_timeline(&self) -> &Arc<dyn ICompositorEffectcraftTimelineProtocol> {
        &self.effectcraft_timeline
    }

    /// Return the EffectCraft mask reveal capability.
    #[must_use]
    pub fn effectcraft_mask_reveal(&self) -> &Arc<dyn ICompositorEffectcraftMaskRevealProtocol> {
        &self.effectcraft_mask_reveal
    }

    /// Return the EffectCraft brush keyframe capability.
    #[must_use]
    pub fn effectcraft_brush_keyframe(
        &self,
    ) -> &Arc<dyn ICompositorEffectcraftBrushKeyframeProtocol> {
        &self.effectcraft_brush_keyframe
    }

    /// Return the EffectCraft drag keyframe capability.
    #[must_use]
    pub fn effectcraft_drag_keyframe(
        &self,
    ) -> &Arc<dyn ICompositorEffectcraftDragKeyframeProtocol> {
        &self.effectcraft_drag_keyframe
    }

    /// Return the EffectCraft camera capability.
    #[must_use]
    pub fn effectcraft_camera(&self) -> &Arc<dyn ICompositorEffectcraftCameraProtocol> {
        &self.effectcraft_camera
    }

    /// Return the persistent EffectCraft session.
    ///
    /// Concrete type (not `Arc<dyn ...>`) because the session is per-run
    /// and will be `!Sync` once PR2/PR3 add its child/pipe/TCP fields;
    /// see plan `d77e51ff` § Container wiring. After `with_aggregates()`
    /// this returns the default (moved-out) session; the live session is
    /// owned by the wired `CompositorCapability`.
    #[must_use]
    pub fn effectcraft_session(&self) -> &EffectcraftSession {
        &self.effectcraft_session
    }

    /// Build a dependency bundle for callers that still need the aggregate seam.
    ///
    /// The `capability` argument is the `ICompositorProtocol` implementation
    /// (typically a `CompositorCapability`) that drives the EffectCraft
    /// pipeline.
    #[must_use]
    pub fn dependencies(
        &self,
        capability: Arc<dyn crate::contract_compositor_protocol::ICompositorProtocol>,
    ) -> CompositorDependencies {
        CompositorDependencies {
            capability,
            effectcraft_setup: Arc::clone(&self.effectcraft_setup),
            effectcraft_importer: Arc::clone(&self.effectcraft_importer),
            effectcraft_timeline: Arc::clone(&self.effectcraft_timeline),
            effectcraft_camera: Arc::clone(&self.effectcraft_camera),
        }
    }
}

impl Default for CompositorContainer {
    fn default() -> Self {
        Self::new()
    }
}
