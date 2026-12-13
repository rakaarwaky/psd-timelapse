//! Smoke test verifying `build_renderer_orchestrator` boots cleanly.

use psd_render::{
    RendererAggregate, RendererOperationVO, RendererRequestVO, build_renderer_orchestrator,
};

#[test]
fn smoke_renderer_orchestrator_boots() {
    let orchestrator = build_renderer_orchestrator(Some("cpu"));
    let resp = orchestrator
        .execute(RendererRequestVO {
            operation: RendererOperationVO::GetActive,
            ..Default::default()
        })
        .expect("GetActive should succeed");
    assert!(!resp.active);
}
