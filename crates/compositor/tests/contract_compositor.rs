//! Contract tests for `psd-compositor` public aggregate seam.

use std::sync::Arc;

use psd_animator::build_animator_orchestrator;
use psd_compositor::{CompositorContainer, CompositorOperationVO, CompositorRequestVO};
use psd_scripting::build_scripting_orchestrator;
use psd_scripting::{
    CapabilitiesLayerClassifier, CapabilitiesManifestWriter, CapabilitiesPsdAdapter,
    CapabilitiesTimelineCalculator,
};
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;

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
fn aggregate_get_active_and_get_stage_succeed_on_wired_container() {
    let container = wired_container();
    let agg = container.orchestrator().expect("orchestrator wired");
    let res = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::GetActive,
            ..Default::default()
        })
        .expect("get_active should succeed");
    assert!(!res.active);

    let stage_res = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::GetStage,
            ..Default::default()
        })
        .expect("get_stage should succeed");
    assert_eq!(stage_res.stage, PipelineStage::Idle);
}
