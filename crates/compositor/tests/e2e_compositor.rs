//! End-to-end tests for `psd-compositor` with real PSD layers.

use std::sync::Arc;

use psd_animator::build_animator_orchestrator;
use psd_compositor::{CompositorContainer, CompositorOperationVO, CompositorRequestVO};
use psd_scripting::build_scripting_orchestrator;
use psd_scripting::{
    CapabilitiesLayerClassifier, CapabilitiesManifestWriter, CapabilitiesPsdAdapter,
    CapabilitiesTimelineCalculator,
};

fn wired_container() -> CompositorContainer {
    CompositorContainer::new().with_aggregates(
        Arc::new(build_scripting_orchestrator(
            Arc::new(CapabilitiesPsdAdapter::new()),
            Arc::new(CapabilitiesLayerClassifier::new()),
            Arc::new(CapabilitiesTimelineCalculator::new()),
            Arc::new(CapabilitiesManifestWriter::new()),
        )),
        Arc::new(build_animator_orchestrator(None, None, None, None)),
    )
}

#[test]
fn e2e_container_wires_subsystems_cleanly() {
    let container = wired_container();
    let agg = container.orchestrator().expect("orchestrator wired");
    let response = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::GetStage,
            ..Default::default()
        })
        .expect("get_stage");
    assert_eq!(
        response.stage,
        psd_shared::taxonomy_pipeline_state_vo::PipelineStage::Idle
    );
}
