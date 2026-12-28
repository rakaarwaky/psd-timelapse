//! Contract tests for `psd-compositor` public aggregate seam.

#[path = "fixture_compositor_container.rs"]
mod common;

use psd_compositor::{CompositorOperationVO, CompositorRequestVO};
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;

#[test]
fn aggregate_get_active_and_get_stage_succeed_on_wired_container() {
    let container = common::wired_container();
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
