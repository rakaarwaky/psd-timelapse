//! Smoke test verifying `SystemContainer` and `build_system_orchestrator` boot cleanly.

use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use psd_system::{ISystemAggregate, SystemOperationVO, SystemRequestVO, build_system_orchestrator};

#[test]
fn smoke_system_orchestrator_boots_without_gpu() {
    let orchestrator = build_system_orchestrator(None, Some("cpu"));
    let resp = orchestrator
        .execute(SystemRequestVO::get_state(None))
        .expect("GetState should succeed");
    assert_eq!(resp.operation, SystemOperationVO::GetState);
    assert_eq!(resp.state, Some(PipelineStage::Idle));
}
