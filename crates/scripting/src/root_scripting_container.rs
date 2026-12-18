//! Dependency wiring for the single Scripting main-stream pipeline (AES702).

use std::sync::Arc;

use crate::agent_scripting_orchestrator::ScriptingOrchestrator;
use crate::capabilities_psd_adapter::CapabilitiesPsdAdapter;
use crate::capabilities_layer_classifier::CapabilitiesLayerClassifier;
use crate::capabilities_manifest_writer::CapabilitiesManifestWriter;
use crate::capabilities_scripting_runner::ScriptingCapability;
use crate::capabilities_timeline_calculator::CapabilitiesTimelineCalculator;
use crate::contract_scripting_protocol::{
    ILayerClassifierProtocol, IManifestWriterProtocol, IPsdInputProtocol, IScriptingProtocol,
    ITimelineCalculatorProtocol,
};

/// Build the only production Scripting agent orchestrator from injected protocols.
#[must_use]
pub fn build_scripting_orchestrator(
    psd_adapter: Arc<dyn IPsdInputProtocol>,
    layer_classifier: Arc<dyn ILayerClassifierProtocol>,
    timeline_calculator: Arc<dyn ITimelineCalculatorProtocol>,
    manifest_writer: Arc<dyn IManifestWriterProtocol>,
) -> ScriptingOrchestrator {
    let capability: Arc<dyn IScriptingProtocol> = Arc::new(ScriptingCapability::new(
        Arc::clone(&psd_adapter),
        Arc::clone(&layer_classifier),
        Arc::clone(&timeline_calculator),
        Arc::clone(&manifest_writer),
    ));
    ScriptingOrchestrator::new(
        Arc::clone(&psd_adapter),
        Arc::clone(&layer_classifier),
        Arc::clone(&timeline_calculator),
        Arc::clone(&manifest_writer),
        capability,
    )
}

/// Own the concrete dependencies for the single Scripting main stream.
pub struct ScriptingContainer {
    orchestrator: ScriptingOrchestrator,
}

impl ScriptingContainer {
    /// Wire the default production Scripting capabilities into one `ScriptingOrchestrator`.
    #[must_use]
    pub fn new() -> Self {
        let psd_adapter: Arc<dyn IPsdInputProtocol> = Arc::new(CapabilitiesPsdAdapter::new());
        let layer_classifier: Arc<dyn ILayerClassifierProtocol> =
            Arc::new(CapabilitiesLayerClassifier::new());
        let timeline_calculator: Arc<dyn ITimelineCalculatorProtocol> =
            Arc::new(CapabilitiesTimelineCalculator::new());
        let manifest_writer: Arc<dyn IManifestWriterProtocol> =
            Arc::new(CapabilitiesManifestWriter::new());
        let orchestrator = build_scripting_orchestrator(
            psd_adapter,
            layer_classifier,
            timeline_calculator,
            manifest_writer,
        );
        Self { orchestrator }
    }

    /// Return the wired `ScriptingOrchestrator` agent.
    #[must_use]
    pub fn orchestrator(&self) -> &ScriptingOrchestrator {
        &self.orchestrator
    }

    /// Take ownership of the wired `ScriptingOrchestrator` (for composition roots
    /// that inject it into another feature's aggregate seam).
    #[must_use]
    pub fn into_orchestrator(self) -> ScriptingOrchestrator {
        self.orchestrator
    }
}

impl Default for ScriptingContainer {
    fn default() -> Self {
        Self::new()
    }
}
