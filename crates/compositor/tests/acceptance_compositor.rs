//! Acceptance tests for `psd-compositor` frame streaming over the aggregate seam.

use std::collections::HashMap;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex};

use image::RgbaImage;
use psd_animator::build_animator_orchestrator;
use psd_compositor::taxonomy_compositor_scene_vo::{
    Scale3, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use psd_compositor::taxonomy_compositor_vo::{
    CanvasRect, CompositedSceneVO, CompositorOperationVO, CompositorRequestVO, ProgressCallback,
    ScreenSpaceTransform,
};
use psd_compositor::CompositorContainer;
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
        (0.0, 0.0, 128.0, 128.0),
        0.92,
    )
    .expect("screen transform");

    CompositedSceneVO {
        source_path: work_dir.join("synthetic.psd"),
        work_dir: work_dir.clone(),
        ecproj_path: work_dir.join("psd-timelapse.ecproj"),
        scripting_manifest_path: work_dir.join("scripting-manifest.json"),
        output_size: (128, 128),
        fps: 30.0,
        total_frames,
        scene_tex_dir: work_dir.join("scene-textures"),
        manifest_layers: vec![],
        animator_layers: HashMap::new(),
        layer_images: HashMap::new(),
        canvas_size: (64, 64),
        scene_origin: (0, 0),
        design_mockup_layers: vec![],
        background_plane: bg,
        canvas_plane: canvas,
        runtime_document_rect: (0, 0, 128, 128),
        doc_canvas_rect: CanvasRect::new(0.0, 0.0, 128.0, 128.0),
        screen_transform,
        camera_distance: 1800.0,
        scene_fit_scale: 1.0,
        ui_scale: 1.0,
    }
}

#[test]
fn acceptance_iter_frames_streams_frames_and_reports_progress() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = wired_container();
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));

    let events: Arc<Mutex<Vec<PipelineProgress>>> = Arc::new(Mutex::new(Vec::new()));
    let events_cb = Arc::clone(&events);
    let callback: ProgressCallback = Arc::new(move |progress: &PipelineProgress| {
        events_cb.lock().expect("lock").push(progress.clone());
    });
    agg.execute(CompositorRequestVO::set_progress_callback(callback))
        .expect("set_progress_callback");

    let total_frames = 12u32;
    let scene = synthetic_scene(total_frames, dir.path());

    let res = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::IterFrames,
            scene: Some(scene),
            ..Default::default()
        })
        .expect("execute iter_frames");
    assert!(!res.active);
    let frames = res.frames.expect("frames present");
    assert_eq!(frames.len(), total_frames as usize);

    let compositing_events = events
        .lock()
        .expect("lock")
        .iter()
        .filter(|p| p.stage == PipelineStage::Compositing)
        .count();
    assert_eq!(compositing_events, total_frames as usize);
    assert!(frames.iter().all(|f| f.camera.is_valid()));
    assert_eq!(
        frames[0].frame_index,
        0,
        "frames stream in monotonic order"
    );
}

#[test]
fn acceptance_cancel_aborts_iter_frames() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = wired_container();
    let agg = Arc::clone(container.orchestrator().expect("orchestrator wired"));

    let scene = synthetic_scene(8, dir.path());
    agg.execute(CompositorRequestVO::cancel())
        .expect("cancel");
    let err = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::IterFrames,
            scene: Some(scene),
            ..Default::default()
        })
        .expect_err("cancelled iter_frames must fail");
    assert!(matches!(
        err,
        psd_compositor::taxonomy_compositor_error::CompositorDomainError::PipelineCancelled(_)
    ));
}
