//! Contract tests verifying Animator aggregate/protocol invariants (AES704).

use std::sync::Arc;

use psd_animator::{
    AnimatorAggregate, AnimatorCapability, AnimatorContainer, AnimatorDomainError,
    AnimatorOperationVO, AnimatorOrchestrator, AnimatorRequestVO, BrushPathAnimator,
    CapabilitiesCameraProjection, DragPathAnimator, ICameraProjectionProtocol, ManifestWriter,
};

#[test]
fn contract_types_are_send_and_sync() {
    fn assert_send_sync<T: Send + Sync>() {}
    assert_send_sync::<AnimatorContainer>();
    assert_send_sync::<AnimatorOrchestrator>();
    assert_send_sync::<AnimatorCapability>();
    assert_send_sync::<BrushPathAnimator>();
    assert_send_sync::<DragPathAnimator>();
    assert_send_sync::<ManifestWriter>();
}

#[test]
fn contract_orchestrator_rejects_missing_inputs_with_domain_error() {
    let container = AnimatorContainer::new();
    let ops = [
        AnimatorOperationVO::ReadManifest,
        AnimatorOperationVO::CalculateTimeline,
        AnimatorOperationVO::Orchestrate,
    ];
    for op in ops {
        let req = AnimatorRequestVO::new(op);
        let err = container
            .orchestrator()
            .execute(req)
            .expect_err("missing required field must error");
        assert!(matches!(err, AnimatorDomainError::Animator(_)));
    }
}

#[test]
fn contract_capability_and_orchestrator_constructible_from_protocols() {
    let writer = Arc::new(ManifestWriter::new());
    let drag = Arc::new(DragPathAnimator::new());
    let brush = Arc::new(BrushPathAnimator::new());
    let camera: Arc<dyn ICameraProjectionProtocol> = Arc::new(CapabilitiesCameraProjection);
    let cap = Arc::new(AnimatorCapability::new(
        writer.clone(),
        drag.clone(),
        brush.clone(),
        camera.clone(),
    ));
    let orch = AnimatorOrchestrator::new(writer, cap);
    let err = orch
        .execute(AnimatorRequestVO::new(AnimatorOperationVO::ReadManifest))
        .expect_err("missing manifest_path");
    assert!(matches!(err, AnimatorDomainError::Animator(_)));
}
