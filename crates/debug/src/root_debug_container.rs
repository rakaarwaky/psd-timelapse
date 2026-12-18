//! Composition root for the Debug feature (AES702 / AES505).
//!
//! Mirrors `modules/debug/src/root_debug_container.py`. Wires
//! `ScriptingAggregate`, `AnimatorAggregate`, `CompositorContainer`'s CPU
//! `IRasterizerProtocol` (§5 step 2 — zero `psd-render` dependency),
//! `IDesignMockupProtocol`, `IInteractionUIProtocol`,
//! `CapabilitiesDebugInspection`, `DebugAggregateImpl`, and `DebugOrchestrator`.

use std::sync::Arc;

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_compositor::contract_compositor_protocol::{
    IDesignMockupProtocol, IInteractionUIProtocol, IRasterizerProtocol,
};
use psd_compositor::root_compositor_container::CompositorContainer;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;

use crate::agent_debug_orchestrator::DebugOrchestrator;
use crate::capabilities_debug_composition::DebugAggregateImpl;
use crate::capabilities_debug_inspection::CapabilitiesDebugInspection;
use crate::contract_debug_aggregate::DebugAggregate;
use crate::contract_debug_protocol::IDebugInspectionProtocol;

/// Build a [`DebugOrchestrator`] from explicit upstream aggregates and a
/// `CompositorContainer` carrying the CPU `IRasterizerProtocol`.
#[must_use]
pub fn build_debug_orchestrator(
    scripting: Arc<dyn ScriptingAggregate>,
    animator: Arc<dyn AnimatorAggregate>,
    design_mockup: Arc<dyn IDesignMockupProtocol>,
    interaction_ui: Arc<dyn IInteractionUIProtocol>,
    rasterizer: Arc<dyn IRasterizerProtocol>,
) -> DebugOrchestrator {
    let inspection: Arc<dyn IDebugInspectionProtocol> =
        Arc::new(CapabilitiesDebugInspection::new(rasterizer));
    let capability: Arc<dyn DebugAggregate> = Arc::new(DebugAggregateImpl::new(
        Arc::clone(&scripting),
        Arc::clone(&animator),
        design_mockup,
        interaction_ui,
        inspection,
    ));
    DebugOrchestrator::new(capability, scripting, animator)
}

/// Own the concrete dependencies for the Debug feature and expose its aggregate.
pub struct DebugContainer {
    scripting: Arc<dyn ScriptingAggregate>,
    animator: Arc<dyn AnimatorAggregate>,
    design_mockup: Arc<dyn IDesignMockupProtocol>,
    interaction_ui: Arc<dyn IInteractionUIProtocol>,
    inspection: Arc<CapabilitiesDebugInspection>,
    capability: Arc<DebugAggregateImpl>,
    orchestrator: Arc<DebugOrchestrator>,
}

impl DebugContainer {
    /// Wire the default production Debug capabilities and upstream aggregates.
    ///
    /// Reaches the CPU `IRasterizerProtocol` implementation through
    /// `CompositorContainer` (§5 step 2), with zero `psd-render` dependency.
    #[must_use]
    pub fn new(
        scripting: Option<Arc<dyn ScriptingAggregate>>,
        animator: Option<Arc<dyn AnimatorAggregate>>,
    ) -> Self {
        let compositor = CompositorContainer::new(scripting, animator, None);
        let scripting = Arc::clone(compositor.scripting());
        let animator = Arc::clone(compositor.animator());
        let design_mockup = Arc::clone(compositor.design_mockup());
        let interaction_ui = Arc::clone(compositor.interaction_ui());
        let rasterizer = Arc::clone(compositor.rasterizer());

        let inspection = Arc::new(CapabilitiesDebugInspection::new(rasterizer));
        let inspection_proto: Arc<dyn IDebugInspectionProtocol> =
            Arc::clone(&inspection) as Arc<dyn IDebugInspectionProtocol>;
        let capability = Arc::new(DebugAggregateImpl::new(
            Arc::clone(&scripting),
            Arc::clone(&animator),
            Arc::clone(&design_mockup),
            Arc::clone(&interaction_ui),
            inspection_proto,
        ));
        let capability_agg: Arc<dyn DebugAggregate> =
            Arc::clone(&capability) as Arc<dyn DebugAggregate>;
        let orchestrator = Arc::new(DebugOrchestrator::new(
            capability_agg,
            Arc::clone(&scripting),
            Arc::clone(&animator),
        ));

        Self {
            scripting,
            animator,
            design_mockup,
            interaction_ui,
            inspection,
            capability,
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

    /// Return the injected Design Mockup capability.
    #[must_use]
    pub fn design_mockup(&self) -> &Arc<dyn IDesignMockupProtocol> {
        &self.design_mockup
    }

    /// Return the injected Interaction UI capability.
    #[must_use]
    pub fn interaction_ui(&self) -> &Arc<dyn IInteractionUIProtocol> {
        &self.interaction_ui
    }

    /// Return the visual-debug frame inspection capability.
    #[must_use]
    pub fn inspection(&self) -> &Arc<CapabilitiesDebugInspection> {
        &self.inspection
    }

    /// Return the concrete `DebugAggregateImpl` capability.
    #[must_use]
    pub fn capability(&self) -> &Arc<DebugAggregateImpl> {
        &self.capability
    }

    /// Return the concrete `DebugOrchestrator` agent.
    #[must_use]
    pub fn orchestrator(&self) -> &Arc<DebugOrchestrator> {
        &self.orchestrator
    }

    /// Return the `DebugAggregate` trait object entry point.
    #[must_use]
    pub fn debug_aggregate(&self) -> Arc<dyn DebugAggregate> {
        Arc::clone(&self.orchestrator) as Arc<dyn DebugAggregate>
    }
}

impl Default for DebugContainer {
    fn default() -> Self {
        Self::new(None, None)
    }
}
