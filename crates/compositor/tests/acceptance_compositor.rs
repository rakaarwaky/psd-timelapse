//! Acceptance tests for `psd-compositor` over the aggregate seam.
//!
//! The EffectCraft pipeline owns all per-frame rendering: `prepare_scene`
//! writes the `.ecproj` and returns the run-static scene description. These
//! tests cover the verbs that survive on `CompositorOperationVO`:
//! `PrepareScene` validation, `GetStage`, `Cancel`, and `SetProgressCallback`.

use std::sync::{Arc, Mutex};

use psd_animator::build_animator_orchestrator;
use psd_compositor::taxonomy_compositor_vo::{CompositorOperationVO, CompositorRequestVO};
use psd_compositor::{CompositorContainer, ProgressCallback};
use psd_scripting::build_scripting_orchestrator;
use psd_scripting::{
    CapabilitiesLayerClassifier, CapabilitiesManifestWriter, CapabilitiesPsdAdapter,
    CapabilitiesTimelineCalculator,
};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};

fn wired_container() -> CompositorContainer {
    CompositorContainer::new().with_aggregates(
        Arc::new(build_scripting_orchestrator(
            Arc::new(CapabilitiesPsdAdapter::new()),
            Arc::new(CapabilitiesLayerClassifier::new()),
            Arc::new(CapabilitiesTimelineCalculator::new()),
            Arc::new(CapabilitiesManifestWriter::new()),
        )),
        Arc::new(build_animator_orchestrator(None, None, None)),
    )
}

#[test]
fn acceptance_cancel_sets_flag_and_get_stage_reports_idle() {
    let container = wired_container();
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));

    let events: Arc<Mutex<Vec<PipelineProgress>>> = Arc::new(Mutex::new(Vec::new()));
    let events_cb = Arc::clone(&events);
    let callback: ProgressCallback = Arc::new(move |progress: &PipelineProgress| {
        events_cb.lock().expect("lock").push(progress.clone());
    });
    agg.execute(CompositorRequestVO::set_progress_callback(callback))
        .expect("set_progress_callback");

    agg.execute(CompositorRequestVO::cancel()).expect("cancel");

    let stage = agg
        .execute(CompositorRequestVO::get_stage())
        .expect("get_stage");
    assert_eq!(stage.stage, PipelineStage::Idle);
    assert!(!stage.active);
}

#[test]
fn acceptance_prepare_scene_requires_operands() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = wired_container();
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));

    // `PrepareScene` without a `psd_path` must be a Validation error.
    let missing_psd = agg.execute(CompositorRequestVO {
        operation: CompositorOperationVO::PrepareScene,
        work_dir: Some(dir.path().to_path_buf()),
        ..Default::default()
    });
    assert!(matches!(
        missing_psd,
        Err(psd_compositor::taxonomy_compositor_error::CompositorDomainError::Validation(_))
    ));

    // Same verb with a missing PSD file must fail with an I/O error.
    let missing_file = agg.execute(CompositorRequestVO {
        operation: CompositorOperationVO::PrepareScene,
        psd_path: Some(dir.path().join("missing.psd")),
        work_dir: Some(dir.path().to_path_buf()),
        ..Default::default()
    });
    assert!(matches!(
        missing_file,
        Err(psd_compositor::taxonomy_compositor_error::CompositorDomainError::Io(_))
    ));
}

#[test]
fn acceptance_cancel_after_completed_run_reports_idle() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = CompositorContainer::new()
        .with_fake_transport()
        .with_aggregates(
            Arc::new(build_scripting_orchestrator(
                Arc::new(CapabilitiesPsdAdapter::new()),
                Arc::new(CapabilitiesLayerClassifier::new()),
                Arc::new(CapabilitiesTimelineCalculator::new()),
                Arc::new(CapabilitiesManifestWriter::new()),
            )),
            Arc::new(build_animator_orchestrator(None, None, None)),
        );
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));

    let fixture = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .join("fixtures")
        .join("fixture-simple.psd");
    let stages: Arc<Mutex<Vec<PipelineStage>>> = Arc::new(Mutex::new(Vec::new()));
    let stages_cb = Arc::clone(&stages);
    let cb: ProgressCallback = Arc::new(move |progress: &PipelineProgress| {
        stages_cb.lock().expect("lock").push(progress.stage);
    });
    agg.execute(CompositorRequestVO::set_progress_callback(cb))
        .expect("set_progress_callback");

    let response = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::PrepareScene,
            psd_path: Some(fixture),
            work_dir: Some(dir.path().to_path_buf()),
            ..Default::default()
        })
        .expect("PrepareScene must succeed over Fake transport");
    let scene = response.scene.expect("prepared scene in response");
    let ecproj = dir.path().join("psd-timelapse.ecproj");
    assert!(ecproj.is_file(), ".ecproj must exist after preparation");
    assert_eq!(scene.ecproj_path, ecproj);

    // The cancel verb must succeed and report an Idle stage when no run is
    // active (the reservation is released by the guard at the end of the run).
    let cancelled = agg.execute(CompositorRequestVO::cancel()).expect("cancel");
    assert!(!cancelled.active);
}
