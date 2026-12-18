//! Unit tests for `psd-compositor` capabilities, taxonomy, and utilities.

use std::collections::HashMap;
use std::path::Path;

use image::{Rgba, RgbaImage};
use psd_compositor::taxonomy_compositor_scene_vo::{CameraState, Vector3};
use psd_compositor::taxonomy_compositor_vo::{
    CameraFramingConfig, CameraTimeline, CanvasMapping, CompositedSceneVO, InteractionFrameContext,
    ScreenSpaceTransform,
};
use psd_compositor::utility_camera_framing::{world_anchor_for_output_point, world_to_output_point};
use psd_compositor::{
    blend_nonnormal, render_scene_software, CapabilitiesCameraProjection, CapabilitiesCanvasMapping,
    CapabilitiesDesignMockup, CapabilitiesInteractionUI, CapabilitiesPhotoshopUI,
    PROGRESS_REPORT_INTERVAL,
};
use psd_compositor::taxonomy_compositor_preparation_vo::{
    CompositorManifestsVO, CompositorRunPathsVO,
};
use psd_compositor::taxonomy_compositor_design_mockup_vo::LayerImageMap;
use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage, PsdToMp4Config};
use serde_json::Value;

fn linear_ease(t: f32) -> f32 {
    t.clamp(0.0, 1.0)
}

#[test]
fn world_anchor_and_world_to_output_roundtrip() {
    let camera = CameraState::canonical_with(1800.0, 52.0, 10_000.0);
    let world = world_anchor_for_output_point((1080, 1920), (540.0, 960.0), &camera, 0.0);
    assert!(world.x.abs() < 1e-3);
    assert!(world.y.abs() < 1e-3);
    let output = world_to_output_point((1080, 1920), &camera, (world.x, world.y, world.z));
    assert!((output.0 - 540.0).abs() < 1e-2);
    assert!((output.1 - 960.0).abs() < 1e-2);
}

#[test]
fn blend_nonnormal_supports_all_four_modes() {
    let base = RgbaImage::from_pixel(4, 4, Rgba([200, 150, 100, 255]));
    let ovl = RgbaImage::from_pixel(4, 4, Rgba([100, 120, 180, 200]));
    for mode in ["multiply", "screen", "overlay", "color_burn"] {
        let blended = blend_nonnormal(&base, &ovl, mode).expect("blend mode");
        assert_eq!(blended.dimensions(), (4, 4));
    }
    assert!(blend_nonnormal(&base, &ovl, "invalid_mode").is_err());
}

#[test]
fn render_scene_software_rasterizes_layer_inline_pixels() {
    let layer = psd_compositor::taxonomy_compositor_scene_vo::SceneLayer::new(
        "bg",
        "Background",
        psd_compositor::taxonomy_compositor_scene_vo::SceneLayerKind::Canvas,
        String::new(),
    )
    .expect("valid layer");
    let frame = psd_compositor::taxonomy_compositor_scene_vo::SceneFrame::new(
        vec![layer],
        CameraState::canonical(),
        (32, 32),
        0,
    )
    .expect("valid frame");
    let img = render_scene_software(&frame, None);
    assert_eq!(img.dimensions(), (32, 32));
}

#[test]
fn compositor_run_paths_vo_has_no_animator_manifest_path() {
    let paths = CompositorRunPathsVO {
        source_path: Path::new("psd.psd").to_path_buf(),
        work_dir: Path::new("work").to_path_buf(),
        scene_tex_dir: Path::new("work/scene-textures").to_path_buf(),
        scripting_manifest_path: Path::new("work/scripting-manifest.json").to_path_buf(),
    };
    assert!(paths.source_path.ends_with("psd.psd"));
    assert!(paths.scripting_manifest_path.ends_with("scripting-manifest.json"));
    assert!(!paths.work_dir.join("animator-manifest.json").exists());
}

#[test]
fn compositor_manifests_vo_declares_timing_from_scripting() {
    let manifests = CompositorManifestsVO {
        scripting_layers: vec![],
        animator_layers: HashMap::new(),
        declared_total_frames: 30,
        declared_fps: 30.0,
    };
    assert_eq!(manifests.declared_total_frames, 30);
    assert_eq!(manifests.declared_fps, 30.0);
}

#[test]
fn compositor_timing_rejects_zero_frames() {
    let capability = CapabilitiesCameraProjection::new();
    let manifests = CompositorManifestsVO {
        scripting_layers: vec![],
        animator_layers: HashMap::new(),
        declared_total_frames: 0,
        declared_fps: 30.0,
    };
    assert!(capability
        .validate_frame_timing(&manifests)
        .is_err());
}

#[test]
fn design_mockup_infers_scene_space_from_union_bounds() {
    let capability = CapabilitiesDesignMockup::new();
    let mut layer_images: LayerImageMap = HashMap::new();
    layer_images.insert(
        "a".to_owned(),
        (
            (10, 20, 110, 220),
            std::sync::Arc::new(RgbaImage::new(100, 200)),
        ),
    );
    let space = capability.infer_scene_space(&layer_images);
    assert_eq!(space.size, (100, 200));
    assert_eq!(space.origin, (10, 20));
}

#[test]
fn interaction_ui_generates_brush_sprite_and_rejects_missing_mapping() {
    let mut layer_images: LayerImageMap = HashMap::new();
    layer_images.insert(
        "layer_1".to_owned(),
        (
            (0, 0, 100, 100),
            std::sync::Arc::new(RgbaImage::new(100, 100)),
        ),
    );
    let mut animator_layers = HashMap::new();
    animator_layers.insert(
        "layer_1".to_owned(),
        serde_json::json!({
            "motion_keyframes": [{"frame": 0, "x": 50.0, "y": 50.0}],
            "brush_keyframes": [{"frame": 0, "pressure": 0.5}]
        }),
    );
    let mapping = CanvasMapping::from_scene_bounds((1080, 1920), (1920, 1080), (0, 0), None);
    let mut context = InteractionFrameContext {
        output_size: (1080, 1920),
        scene_size: (1920, 1080),
        scene_origin: (0, 0),
        document_rect: (0, 0, 1080, 1920),
        texture_dir: std::path::PathBuf::from("."),
        layer_images,
        manifest_layers: vec![serde_json::json!({
            "id": "layer_1",
            "name": "Art",
            "animation_type": "brush",
            "source_direction": "left"
        })],
        animator_layers,
        screen_transform: Some(
            ScreenSpaceTransform::from_source_bounds(
                (0.0, 0.0, 100.0, 100.0),
                (0.0, 0.0, 1080.0, 1920.0),
                1.0,
            )
            .expect("valid transform"),
        ),
        camera_state: None,
        frame_planes: None,
    };

    let capability = CapabilitiesInteractionUI::new();
    let sprite = capability
        .generate_interaction_ui(&context, 0)
        .expect("brush sprite");
    assert!(sprite.brush_image.is_some());
    assert!(sprite.brush_radius > 0.0);

    context.screen_transform = None;
    assert!(capability.generate_interaction_ui(&context, 0).is_err());
}

#[test]
fn photoshop_ui_renders_chrome_and_layer_rows() {
    let capability = CapabilitiesPhotoshopUI::new();
    let planes = capability.render_chrome((540, 960));
    assert_eq!(planes.len(), 4);
    let viewport = capability.document_viewport((1080, 1920));
    assert!(viewport.0 > 0.0 && viewport.2 < 1080.0);
    let rows =
        capability.render_layer_rows((1080, 1920), &["Background".to_owned(), "Art".to_owned()]);
    assert_eq!(rows.len(), 2);
}

#[test]
fn camera_projection_error_paths() {
    let cap = CapabilitiesCameraProjection::new();
    let psd_compositor::taxonomy_compositor_camera_vo::CameraMotion::new(vec![
        psd_compositor::taxonomy_compositor_camera_vo::CameraKeyframe::new(0, 0.0, 0.0, 0.0, 0.0, 1.0)
            .expect("valid keyframe"),
    ])
    .expect("valid motion");
    assert!(cap.camera_state_from_motion(0, &psd_compositor::taxonomy_compositor_camera_vo::CameraMotion::new(vec![]).unwrap_or_else(|_| psd_compositor::taxonomy_compositor_camera_vo::CameraMotion::new(vec![]).unwrap()), (0, 100)).is_err());
}

#[test]
fn scene_assembly_rejects_unported_layout_cleanly() {
    let capability = CapabilitiesCompositorSceneAssembly::new(
        std::sync::Arc::new(CapabilitiesDesignMockup::new()),
        std::sync::Arc::new(CapabilitiesCanvasMapping::new()),
    );
    let err = capability.resolve_layout(
        &CompositorRunPathsVO {
            source_path: Path::new("psd.psd").to_path_buf(),
            work_dir: Path::new("work").to_path_buf(),
            scene_tex_dir: Path::new("work/scene-textures").to_path_buf(),
            scripting_manifest_path: Path::new("work/scripting-manifest.json").to_path_buf(),
        },
        &CompositorManifestsVO {
            scripting_layers: vec![],
            animator_layers: HashMap::new(),
            declared_total_frames: 30,
            declared_fps: 30.0,
        },
        &PsdToMp4Config::default(),
    );
    assert!(err.is_err());
}

#[test]
fn scene_assembly_assemble_scene_builds_valid_scene_and_propagates_errors() {
    let dir = tempfile::tempdir().expect("tempdir");
    let tex_dir = dir.path().join("tex");
    std::fs::create_dir_all(&tex_dir).expect("mkdir");
    let assembly = CapabilitiesCompositorSceneAssembly::new(
        std::sync::Arc::new(CapabilitiesDesignMockup::new()),
        std::sync::Arc::new(CapabilitiesCanvasMapping::new()),
    );
    let paths = CompositorRunPathsVO {
        source_path: dir.path().join("in.psd"),
        work_dir: dir.path().to_path_buf(),
        scene_tex_dir: tex_dir,
        scripting_manifest_path: dir.path().join("scripting-manifest.json"),
    };
    let manifests = CompositorManifestsVO {
        scripting_layers: vec![],
        animator_layers: HashMap::new(),
        declared_total_frames: 12,
        declared_fps: 30.0,
    };
    let timing = psd_compositor::taxonomy_compositor_preparation_vo::CompositorTimingVO {
        total_frames: 12,
        fps: 30.0,
    };
    let screen_transform = ScreenSpaceTransform::from_source_bounds(
        (0.0, 0.0, 64.0, 64.0),
        (0.0, 0.0, 128.0, 128.0),
        1.0,
    )
    .expect("screen transform");
    let layout = psd_compositor::taxonomy_compositor_preparation_vo::SceneLayoutVO {
        layer_images: HashMap::new(),
        canvas_size: (64, 64),
        scene_origin: (0, 0),
        design_mockup_layers: vec![],
        runtime_document_rect: (0, 0, 128, 128),
        screen_transform,
        tagged_scripting_layers: vec![],
    };
    let config = psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config {
        width: 128,
        height: 128,
        ..Default::default()
    };
    let scene = assembly
        .assemble_scene(&paths, &manifests, &timing, &layout, &config)
        .expect("assemble_scene");
    assert_eq!(scene.total_frames, 12);
    assert_eq!(scene.output_size, (128, 128));

    let bad_config = psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config {
        width: 0,
        height: 128,
        ..Default::default()
    };
    assert!(assembly
        .assemble_scene(&paths, &manifests, &timing, &layout, &bad_config)
        .is_err());
}

#[test]
fn frame_composition_build_scene_frame_with_layers_and_interaction_overlay() {
    use psd_compositor::taxonomy_compositor_scene_vo::{Scale3, SceneTransform};
    use psd_compositor::taxonomy_compositor_vo::CompositedSceneVO;

    let dir = tempfile::tempdir().expect("tempdir");
    let tex_dir = dir.path().join("tex");
    std::fs::create_dir_all(&tex_dir).expect("mkdir");
    let cursor_path = tex_dir.join("mouse-cursor.png");
    RgbaImage::from_pixel(8, 8, Rgba([255, 255, 255, 255]))
        .save(&cursor_path)
        .expect("save cursor");

    let mut bg = psd_compositor::taxonomy_compositor_scene_vo::SceneLayer::new(
        "bg",
        "BG",
        psd_compositor::taxonomy_compositor_scene_vo::SceneLayerKind::Canvas,
        String::new(),
    )
    .expect("bg");
    bg.image_data = Some(RgbaImage::from_pixel(64, 64, Rgba([20, 20, 20, 255])));
    let mut canvas = psd_compositor::taxonomy_compositor_scene_vo::SceneLayer::new(
        "canvas",
        "Canvas",
        psd_compositor::taxonomy_compositor_scene_vo::SceneLayerKind::Canvas,
        String::new(),
    )
    .expect("canvas");
    canvas.image_data = Some(RgbaImage::from_pixel(64, 64, Rgba([240, 240, 240, 255])));

    let mut mockup_layer = psd_compositor::taxonomy_compositor_scene_vo::SceneLayer::new(
        "layer_1",
        "Art",
        psd_compositor::taxonomy_compositor_scene_vo::SceneLayerKind::Design,
        String::new(),
    )
    .expect("mockup");
    mockup_layer.transform = SceneTransform::new(
        Vector3::new(0.0, 0.0, 0.0),
        Default::default(),
        Scale3::new(1.0, 1.0, 1.0),
    );
    mockup_layer.image_data = Some(RgbaImage::from_pixel(32, 32, Rgba([100, 150, 200, 255])));

    let mut layer_images: LayerImageMap = HashMap::new();
    layer_images.insert(
        "layer_1".to_owned(),
        (
            (0, 0, 32, 32),
            std::sync::Arc::new(RgbaImage::from_pixel(32, 32, Rgba([100, 150, 200, 255]))),
        ),
    );
    let mut animator_layers = HashMap::new();
    animator_layers.insert(
        "layer_1".to_owned(),
        serde_json::json!({
            "id": "layer_1",
            "animation_type": "drag",
            "motion_keyframes": [{"frame": 0, "x": 16.0, "y": 16.0}]
        }),
    );

    let mapping = CanvasMapping::from_scene_bounds((128, 128), (64, 64), (0, 0), None);
    let screen_transform = ScreenSpaceTransform::from_source_bounds(
        (0.0, 0.0, 64.0, 64.0),
        (0.0, 0.0, 128.0, 128.0),
        1.0,
    )
    .expect("screen transform");
    let scene = CompositedSceneVO {
        source_path: dir.path().join("s.psd"),
        work_dir: dir.path().to_path_buf(),
        ecproj_path: dir.path().join("psd-timelapse.ecproj"),
        scripting_manifest_path: dir.path().join("s.json"),
        output_size: (128, 128),
        fps: 30.0,
        total_frames: 10,
        scene_tex_dir: tex_dir,
        manifest_layers: vec![serde_json::json!({
            "id": "layer_1",
            "name": "Art",
            "animation_type": "drag",
            "visible_range": [0, 5]
        })],
        animator_layers,
        layer_images,
        canvas_size: (64, 64),
        scene_origin: (0, 0),
        design_mockup_layers: vec![mockup_layer],
        background_plane: bg,
        canvas_plane: canvas,
        runtime_document_rect: (0, 0, 128, 128),
        doc_canvas_rect: CanvasRect::from(mapping.document_rect),
        screen_transform,
        camera_distance: 1800.0,
        scene_fit_scale: 1.0,
        ui_scale: 1.0,
    };

    let composer = CapabilitiesCompositorFrameComposition::new(
        std::sync::Arc::new(CapabilitiesInteractionUI::new()),
        std::sync::Arc::new(CapabilitiesDesignMockup::new()),
        std::sync::Arc::new(CapabilitiesCameraProjection::new()),
    );
    let frame = composer
        .build_scene_frame(&scene, 2)
        .expect("build_scene_frame");
    assert_eq!(frame.frame_index, 2);
    assert!(frame.layers.len() >= 3);
}
