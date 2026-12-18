//! Dogfood tests for `psd-compositor` error paths and cancellation.

use std::collections::HashMap;
use std::sync::{Arc, Mutex};

use image::RgbaImage;
use psd_animator::build_animator_orchestrator;
use psd_compositor::{CompositorContainer, CompositorOperationVO, CompositorRequestVO};
use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
use psd_compositor::taxonomy_compositor_scene_vo::{
    Scale3, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use psd_compositor::taxonomy_compositor_vo::{
    CanvasRect, CompositedSceneVO, CompositorOperationVO, CompositorRequestVO, ProgressCallback,
    ScreenSpaceTransform,
};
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

fn synthetic_scene(total_frames: u32, work_dir: &std::path::Path) -> CompositedSceneVO {
    let mut bg =
        SceneLayer::new("bg", "BG", SceneLayerKind::Canvas, String::new()).expect("bg layer");
    bg.transform = SceneTransform::new(
        Vector3::new(0.0, 0.0, -200.0),
        Default::default(),
        Scale3::new(1.0, 1.0, 1.0),
    );
    bg.image_data = Some(RgbaImage::from_pixel(64, 64, image::Rgba([0, 0, 0, 255])));

    let mut canvas = SceneLayer::new("canvas", "Canvas", SceneLayerKind::Canvas, String::new())
        .expect("canvas layer");
    canvas.transform = SceneTransform::new(
        Vector3::new(0.0, 0.0, -100.0),
        Default::default(),
        Scale3::new(1.0, 1.0, 1.0),
    );
    canvas.image_data = Some(RgbaImage::from_pixel(
        64,
        64,
        image::Rgba([255, 255, 255, 255]),
    ));

    let screen_transform = ScreenSpaceTransform::from_source_bounds(
        (0.0, 0.0, 64.0, 64.0),
        (0.0, 0.0, 64.0, 64.0),
        1.0,
    )
    .expect("screen transform");

    CompositedSceneVO {
        source_path: work_dir.join("synthetic.psd"),
        work_dir: work_dir.to_path_buf(),
        ecproj_path: work_dir.join("psd-timelapse.ecproj"),
        scripting_manifest_path: work_dir.join("s.json"),
        output_size: (64, 64),
        fps: 30.0,
        total_frames,
        scene_tex_dir: work_dir.join("tex"),
        manifest_layers: vec![],
        animator_layers: HashMap::new(),
        layer_images: HashMap::new(),
        canvas_size: (64, 64),
        scene_origin: (0, 0),
        design_mockup_layers: vec![],
        background_plane: bg,
        canvas_plane: canvas,
        runtime_document_rect: (0, 0, 64, 64),
        doc_canvas_rect: CanvasRect::new(0.0, 0.0, 64.0, 64.0),
        screen_transform,
        camera_distance: 1800.0,
        scene_fit_scale: 1.0,
        ui_scale: 1.0,
    }
}

#[test]
fn dogfood_wired_container_stage_query() {
    let container = wired_container();
    let agg = container.orchestrator().expect("orchestrator wired");
    let res = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::GetStage,
            ..Default::default()
        })
        .expect("get_stage");
    assert_eq!(res.stage, PipelineStage::Idle);
}

#[test]
fn dogfood_prepare_scene_rejects_missing_and_non_psd_inputs() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = wired_container();
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));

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
    let container = wired_container();
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));
    let res = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::Cancel,
            ..Default::default()
        })
        .expect("cancel");
    assert!(!res.active);
}

#[test]
fn dogfood_cancel_aborts_iter_frames_and_sets_cancelled_stage() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = wired_container();
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));

    let scene = synthetic_scene(4, dir.path());

    let stages: Arc<Mutex<Vec<PipelineStage>>> = Arc::new(Mutex::new(Vec::new()));
    let stages_cb = Arc::clone(&stages);
    let cb: ProgressCallback = Arc::new(move |progress: &PipelineProgress| {
        stages_cb.lock().expect("lock").push(progress.stage);
    });
    agg.execute(CompositorRequestVO::set_progress_callback(cb))
        .expect("set_progress_callback");

    agg.execute(CompositorRequestVO::cancel()).expect("cancel");
    let err = agg
        .execute(CompositorRequestVO::iter_frames(scene))
        .expect_err("cancelled iter_frames must fail");
    assert!(matches!(err, CompositorDomainError::PipelineCancelled(_)));
    assert!(
        stages
            .lock()
            .expect("lock")
            .contains(&PipelineStage::Cancelled),
        "expected Cancelled progress event"
    );
    let agg_clone = agg.clone();
    let stage_resp = agg_clone
        .execute(CompositorRequestVO::get_stage())
        .expect("get_stage");
    assert_eq!(stage_resp.stage, PipelineStage::Idle);
}

#[test]
fn dogfood_execute_validation_errors_on_missing_operands() {
    let container = wired_container();
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));

    let missing_psd = agg.execute(CompositorRequestVO {
        operation: CompositorOperationVO::PrepareScene,
        psd_path: None,
        work_dir: Some(std::path::PathBuf::from("/tmp")),
        ..Default::default()
    });
    assert!(matches!(
        missing_psd,
        Err(CompositorDomainError::Validation(_))
    ));

    let missing_work_dir = agg.execute(CompositorRequestVO {
        operation: CompositorOperationVO::PrepareScene,
        psd_path: Some(std::path::PathBuf::from("a.psd")),
        work_dir: None,
        ..Default::default()
    });
    assert!(matches!(
        missing_work_dir,
        Err(CompositorDomainError::Validation(_))
    ));

    let missing_scene = agg.execute(CompositorRequestVO {
        operation: CompositorOperationVO::IterFrames,
        scene: None,
        ..Default::default()
    });
    assert!(matches!(
        missing_scene,
        Err(CompositorDomainError::Validation(_))
    ));

    let missing_cb = agg.execute(CompositorRequestVO {
        operation: CompositorOperationVO::SetProgressCallback,
        progress_callback: None,
        ..Default::default()
    });
    assert!(matches!(
        missing_cb,
        Err(CompositorDomainError::Validation(_))
    ));
}
