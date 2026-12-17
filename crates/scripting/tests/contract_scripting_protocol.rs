//! Contract tests verifying protocol and aggregate trait conformance (AES103 / AES704).

use std::sync::Arc;

use psd_scripting::{
    CapabilitiesCraftPsdAdapter, CapabilitiesLayerClassifier, CapabilitiesScriptingManifestWriter,
    CapabilitiesTimelineCalculator, ILayerClassifierProtocol, IManifestWriterProtocol,
    IPsdInputProtocol, IScriptingProtocol, ITimelineCalculatorProtocol, ScriptingAggregate,
    ScriptingCapability, ScriptingContainer, ScriptingError, ScriptingOperationVO,
    ScriptingOrchestrator, ScriptingRequestVO,
};

fn assert_send_sync<T: Send + Sync>() {}

#[test]
fn contract_capabilities_implement_protocols_and_are_send_sync() {
    assert_send_sync::<CapabilitiesCraftPsdAdapter>();
    assert_send_sync::<CapabilitiesLayerClassifier>();
    assert_send_sync::<CapabilitiesTimelineCalculator>();
    assert_send_sync::<CapabilitiesScriptingManifestWriter>();
    assert_send_sync::<ScriptingCapability>();
    assert_send_sync::<ScriptingOrchestrator>();
    assert_send_sync::<ScriptingContainer>();

    let psd_adapter: Arc<dyn IPsdInputProtocol> = Arc::new(CapabilitiesCraftPsdAdapter::new());
    let layer_classifier: Arc<dyn ILayerClassifierProtocol> =
        Arc::new(CapabilitiesLayerClassifier::new());
    let timeline_calculator: Arc<dyn ITimelineCalculatorProtocol> =
        Arc::new(CapabilitiesTimelineCalculator::new());
    let manifest_writer: Arc<dyn IManifestWriterProtocol> =
        Arc::new(CapabilitiesScriptingManifestWriter::new());

    let capability: Arc<dyn IScriptingProtocol> = Arc::new(ScriptingCapability::new(
        Arc::clone(&psd_adapter),
        Arc::clone(&layer_classifier),
        Arc::clone(&timeline_calculator),
        Arc::clone(&manifest_writer),
    ));

    let orchestrator: Arc<dyn ScriptingAggregate> = Arc::new(ScriptingOrchestrator::new(
        Arc::clone(&psd_adapter),
        layer_classifier,
        timeline_calculator,
        manifest_writer,
        capability,
    ));

    // Exercise dynamic dispatch through Arc<dyn ScriptingAggregate>.
    let err = orchestrator
        .execute(ScriptingRequestVO::new(ScriptingOperationVO::ParsePsd))
        .unwrap_err();
    assert!(matches!(err, ScriptingError::InvalidRequest { .. }));
}
