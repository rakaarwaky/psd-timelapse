//! End-to-end tests for `psd-compositor` with real PSD layers.

#[path = "fixture_compositor_container.rs"]
mod common;

use psd_compositor::{CompositorOperationVO, CompositorRequestVO};

#[test]
fn e2e_container_wires_subsystems_cleanly() {
    let container = common::wired_container();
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
