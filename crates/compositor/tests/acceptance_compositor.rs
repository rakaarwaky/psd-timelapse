//! Acceptance tests for `psd-compositor` (§5 cycle break + frame streaming).

use std::collections::HashMap;
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};

use image::RgbaImage;
use psd_compositor::contract_compositor_protocol::ISurfaceDigestProtocol;
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, Scale3, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use psd_compositor::taxonomy_compositor_vo::{
    CanvasMapping, CompositedSceneVO, CompositorOperationVO, CompositorRequestVO,
    ScreenSpaceTransform,
};
use psd_compositor::{CompositorContainer, PROGRESS_REPORT_INTERVAL};
use psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config;

struct DigestCounter(Arc<AtomicUsize>);

impl ISurfaceDigestProtocol for DigestCounter {
    fn invalidate_digest_cache(&self) {
        self.0.fetch_add(1, Ordering::SeqCst);
    }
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

    let mapping = CanvasMapping::from_scene_bounds((128, 128), (64, 64), (0, 0), None);
    let screen_transform = ScreenSpaceTransform::from_source_bounds(
        (0.0, 0.0, 64.0, 64.0),
        (0.0, 0.0, 128.0, 128.0),
        0.92,
    )
    .expect("screen transform");

    CompositedSceneVO {
        source_path: work_dir.join("synthetic.psd"),
        scripting_manifest_path: work_dir.join("scripting-manifest.json"),
        animator_manifest_path: work_dir.join("animator-manifest.json"),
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
        doc_canvas_rect: mapping.document_rect,
        screen_transform,
        mapping,
        camera_distance: 1800.0,
        scene_fit_scale: 1.0,
        ui_scale: 1.0,
    }
}

#[test]
fn acceptance_iter_frames_invalidates_digest_per_frame_and_rasterizes() {
    let dir = tempfile::tempdir().expect("tempdir");
    let digest_calls = Arc::new(AtomicUsize::new(0));
    let digest: Arc<dyn ISurfaceDigestProtocol> =
        Arc::new(DigestCounter(Arc::clone(&digest_calls)));

    let scripting: Arc<dyn psd_scripting::contract_scripting_aggregate::ScriptingAggregate> =
        Arc::new(
            psd_scripting::root_scripting_container::build_scripting_orchestrator(
                Arc::new(psd_scripting::capabilities_craft_psd_adapter::CapabilitiesCraftPsdAdapter::new()),
                Arc::new(psd_scripting::capabilities_layer_classifier::CapabilitiesLayerClassifier::new()),
                Arc::new(psd_scripting::capabilities_timeline_calculator::CapabilitiesTimelineCalculator::new()),
                Arc::new(psd_scripting::capabilities_scripting_manifest_writer::CapabilitiesScriptingManifestWriter::new()),
            ),
        );
    let animator = Arc::new(
        psd_animator::root_animator_container::build_animator_orchestrator(None, None, None),
    );
    let container = CompositorContainer::with_surface_digest(
        scripting,
        animator,
        digest,
        PsdToMp4Config::default(),
    );

    let total_frames = (PROGRESS_REPORT_INTERVAL + 2) as u32;
    let scene = synthetic_scene(total_frames, dir.path());
    let frames = container
        .concrete_orchestrator()
        .iter_frames(&scene)
        .expect("iter_frames");
    assert_eq!(frames.len(), total_frames as usize);
    assert_eq!(digest_calls.load(Ordering::SeqCst), total_frames as usize);

    let img = container
        .rasterizer()
        .rasterize(&frames[0])
        .expect("rasterize frame 0");
    assert_eq!(img.dimensions(), (128, 128));

    let res = container
        .orchestrator()
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::IterFrames,
            scene: Some(scene),
            ..Default::default()
        })
        .expect("execute iter_frames");
    assert!(!res.active);
    let _ = CameraState::canonical();
}
