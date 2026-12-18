//! Smoke tests for `psd-compositor`.

use psd_compositor::taxonomy_compositor_vo::{CompositorOperationVO, CompositorRequestVO};
use psd_compositor::{CompositorContainer, PROGRESS_REPORT_INTERVAL};
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;

#[test]
fn smoke_container_construction_and_stage_query() {
    let container = CompositorContainer::default();
    let response = container
        .orchestrator()
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::GetStage,
            ..Default::default()
        })
        .expect("get_stage");
    assert_eq!(response.stage, PipelineStage::Idle);
    assert_eq!(PROGRESS_REPORT_INTERVAL, 10);
}
