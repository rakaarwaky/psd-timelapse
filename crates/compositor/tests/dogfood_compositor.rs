//! Dogfood tests for `psd-compositor` error paths and cancellation.

use std::sync::Arc;

use psd_compositor::CompositorContainer;
use psd_compositor::contract_compositor_aggregate::CompositorAggregate;
use psd_compositor::taxonomy_compositor_vo::{CompositorOperationVO, CompositorRequestVO};

#[test]
fn dogfood_prepare_scene_rejects_missing_and_non_psd_inputs() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = CompositorContainer::default();
    let agg: Arc<dyn CompositorAggregate> = container.orchestrator();

    let missing = agg.execute(CompositorRequestVO {
        operation: CompositorOperationVO::PrepareScene,
        psd_path: Some(dir.path().join("missing.psd")),
        work_dir: Some(dir.path().to_path_buf()),
        ..Default::default()
    });
    assert!(missing.is_err());

    let bad_ext = dir.path().join("not_a_psd.psb");
    std::fs::write(&bad_ext, b"8BPS").expect("write psb");
    let unsupported = agg.execute(CompositorRequestVO {
        operation: CompositorOperationVO::PrepareScene,
        psd_path: Some(bad_ext),
        work_dir: Some(dir.path().to_path_buf()),
        ..Default::default()
    });
    assert!(unsupported.is_err());
}

#[test]
fn dogfood_cancel_sets_flag_without_panicking() {
    let container = CompositorContainer::default();
    let agg = container.orchestrator();
    let res = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::Cancel,
            ..Default::default()
        })
        .expect("cancel");
    assert!(!res.active);
}
