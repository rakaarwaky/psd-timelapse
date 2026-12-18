//! Smoke tests for `psd-compositor`.

use std::sync::Arc;

use psd_animator::build_animator_orchestrator;
use psd_compositor::taxonomy_compositor_vo::{CompositorOperationVO, CompositorRequestVO};
use psd_compositor::{CompositorContainer, PROGRESS_REPORT_INTERVAL};
use psd_scripting::build_scripting_orchestrator;
use psd_scripting::{
    CapabilitiesLayerClassifier, CapabilitiesManifestWriter, CapabilitiesPsdAdapter,
    CapabilitiesTimelineCalculator,
};

#[test]
fn smoke_wired_container_stage_query() {
    let container = CompositorContainer::new().with_aggregates(
        Arc::new(build_scripting_orchestrator(
            Arc::new(CapabilitiesPsdAdapter::new()),
            Arc::new(CapabilitiesLayerClassifier::new()),
            Arc::new(CapabilitiesTimelineCalculator::new()),
            Arc::new(CapabilitiesManifestWriter::new()),
        )),
        Arc::new(build_animator_orchestrator(None, None, None)),
    );
    let response = container
        .orchestrator()
        .expect("orchestrator wired")
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::GetStage,
            ..Default::default()
        })
        .expect("get_stage");
    assert_eq!(
        response.stage,
        psd_shared::taxonomy_pipeline_state_vo::PipelineStage::Idle
    );
    assert_eq!(PROGRESS_REPORT_INTERVAL, 10);
}
