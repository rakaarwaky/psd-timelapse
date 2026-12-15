//! Unit tests for `psd-compositor` capabilities, taxonomy, and utilities.

use std::collections::HashMap;
use std::fs;
use std::io::Write;
use std::path::Path;

use image::{ImageBuffer, Rgba, RgbaImage};
use psd_compositor::contract_compositor_protocol::{
    ICameraProjectionProtocol, ICompositorRunPlanningProtocol, ICompositorSceneAssemblyProtocol,
    IDesignMockupProtocol, IInteractionUIProtocol,
};
use psd_compositor::taxonomy_compositor_preparation_vo::{
    CompositorManifestsVO, CompositorRunPathsVO, SCENE_TEXTURE_DIR,
};
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneLayer, SceneLayerKind, Vector3,
};
use psd_compositor::taxonomy_compositor_vo::{
    CameraFramingConfig, CameraKeyframe, CameraMotion, CameraTimeline, CanvasMapping,
    InteractionFrameContext, InteractionSpriteVO, ScreenSpaceTransform,
};
use psd_compositor::taxonomy_design_mockup_vo::LayerImageMap;
use psd_compositor::utility_camera_framing::{compute_frame_camera_state, scale_scene_layers};
use psd_compositor::{
    CapabilitiesCameraProjection, CapabilitiesCanvasMapping, CapabilitiesCompositorRunPlanning,
    CapabilitiesCompositorSceneAssembly, CapabilitiesDesignMockup, CapabilitiesInteractionUI,
    CapabilitiesPhotoshopUI, blend_nonnormal, world_anchor_for_output_point, world_to_output_point,
};
use serde_json::Value;

fn linear_ease(t: f32) -> f32 {
    t.clamp(0.0, 1.0)
}

#[test]
fn camera_state_from_motion_returns_valid_state() {
    let cap = CapabilitiesCameraProjection::new();
    let motion = CameraMotion::new(vec![
        CameraKeyframe::new(0, 0.0, 0.0, 0.0, 0.0, 1.0).expect("valid keyframe"),
    ])
    .expect("valid motion");
    let state = cap
        .camera_state_from_motion(0, &motion, (1080, 1920))
        .expect("camera state");
    assert!(state.is_valid());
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
fn scale_scene_layers_applies_factor() {
    let mut layer = SceneLayer::new("l1", "Layer 1", SceneLayerKind::Design, String::new())
        .expect("valid layer");
    layer.transform.position = Vector3::new(10.0, 20.0, -1.0);
    let scaled = scale_scene_layers(&[layer], 0.5);
    assert!((scaled[0].transform.position.x - 5.0).abs() < 1e-5);
    assert!((scaled[0].transform.scale.x - 0.5).abs() < 1e-5);
}

#[test]
fn compute_frame_camera_state_empty_returns_canonical() {
    let manifest_layers: [Value; 0] = [];
    let timeline = CameraTimeline::from_manifest_layers(&manifest_layers);
    let framing = CameraFramingConfig {
        scene_size: (1920, 1080),
        scene_origin: (0, 0),
        scene_scale: 1.0,
        camera_distance: 1800.0,
        target_center: (540.0, 808.5),
        output_size: (1080, 1920),
        focal_length: 52.0,
    };
    let camera = compute_frame_camera_state(
        &manifest_layers,
        &LayerImageMap::new(),
        &HashMap::new(),
        0,
        &framing,
        linear_ease,
        Some(&timeline),
    );
    assert!(camera.is_valid());
}

fn seed_manifests(dir: &Path) -> CompositorRunPathsVO {
    let scene_tex_dir = dir.join(SCENE_TEXTURE_DIR);
    fs::create_dir_all(&scene_tex_dir).expect("create scene_tex_dir");
    let scripting = dir.join("scripting-manifest.json");
    let animator = dir.join("animator-manifest.json");
    let mut file = fs::File::create(&scripting).expect("create scripting");
    file.write_all(
        br#"{"layers":[{"id":"layer_1","animation_type":"brush","visible_range":[0,30]}]}"#,
    )
    .expect("write scripting");
    let mut file = fs::File::create(&animator).expect("create animator");
    file.write_all(br#"{"total_frames":30,"fps":30,"layers":[{"id":"layer_1"}]}"#)
        .expect("write animator");
    CompositorRunPathsVO {
        source_path: dir.join("psd.psd"),
        work_dir: dir.to_path_buf(),
        scene_tex_dir,
        scripting_manifest_path: scripting,
        animator_manifest_path: animator,
    }
}

#[test]
fn run_planning_reads_validates_and_archives_manifests() {
    let dir = tempfile::tempdir().expect("tempdir");
    let paths = seed_manifests(dir.path());
    let capability = CapabilitiesCompositorRunPlanning::new();
    let manifests = capability
        .read_generated_manifests(&paths)
        .expect("read manifests");
    assert_eq!(manifests.declared_total_frames, 30);
    assert_eq!(manifests.declared_fps, 30.0);
    let timing = capability
        .validate_frame_timing(&manifests)
        .expect("validate timing");
    assert_eq!(timing.total_frames, 30);
    capability
        .archive_generated_manifests(&paths)
        .expect("archive manifests");
    assert!(
        dir.path()
            .join("manifests/scripting-manifest.json")
            .exists()
    );
    assert!(dir.path().join("manifests/animator-manifest.json").exists());
}

#[test]
fn validate_frame_timing_rejects_zero_frames() {
    let capability = CapabilitiesCompositorRunPlanning::new();
    let manifests = CompositorManifestsVO {
        scripting_layers: vec![],
        animator_layers: HashMap::new(),
        declared_total_frames: 0,
        declared_fps: 30.0,
    };
    assert!(capability.validate_frame_timing(&manifests).is_err());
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
        canvas_mapping: Some(mapping),
        camera_state: None,
        frame_planes: None,
    };

    let capability = CapabilitiesInteractionUI::new();
    let sprite = capability
        .generate_interaction_ui(&context, 0)
        .expect("brush sprite");
    assert!(sprite.brush_image.is_some());
    assert!(sprite.brush_radius > 0.0);

    context.canvas_mapping = None;
    assert!(capability.generate_interaction_ui(&context, 0).is_err());
    assert!(InteractionSpriteVO::empty().is_empty());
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
fn blend_nonnormal_supports_all_four_modes() {
    let base = ImageBuffer::from_pixel(4, 4, Rgba([200, 150, 100, 255]));
    let ovl = ImageBuffer::from_pixel(4, 4, Rgba([100, 120, 180, 200]));
    for mode in ["multiply", "screen", "overlay", "color_burn"] {
        let blended = blend_nonnormal(&base, &ovl, mode).expect("blend mode");
        assert_eq!(blended.dimensions(), (4, 4));
    }
    assert!(blend_nonnormal(&base, &ovl, "invalid_mode").is_err());
}

#[test]
fn scene_assembly_rejects_unported_layout_cleanly() {
    let capability = CapabilitiesCompositorSceneAssembly::new(
        std::sync::Arc::new(CapabilitiesDesignMockup::new()),
        std::sync::Arc::new(CapabilitiesCanvasMapping::new()),
    );
    let err = capability.resolve_layout(
        &CompositorRunPathsVO {
            source_path: std::path::PathBuf::from("psd.psd"),
            work_dir: std::path::PathBuf::from("work"),
            scene_tex_dir: std::path::PathBuf::from("work/scene-textures"),
            scripting_manifest_path: std::path::PathBuf::from("work/scripting.json"),
            animator_manifest_path: std::path::PathBuf::from("work/animator.json"),
        },
        &CompositorManifestsVO {
            scripting_layers: vec![],
            animator_layers: HashMap::new(),
            declared_total_frames: 30,
            declared_fps: 30.0,
        },
        &psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config::default(),
    );
    assert!(err.is_err());
}

#[test]
fn camera_projection_error_paths_and_full_frame_plane_scale() {
    let cap = CapabilitiesCameraProjection::new();
    let motion = CameraMotion::new(vec![
        CameraKeyframe::new(0, 0.0, 0.0, 0.0, 0.0, 1.0).expect("valid keyframe"),
    ])
    .expect("valid motion");
    assert!(cap.camera_state_from_motion(0, &motion, (0, 100)).is_err());
    assert!(cap.camera_state_from_motion(0, &motion, (100, 0)).is_err());

    let cam = CameraState::canonical();
    assert!(
        cap.plane_scale_for_full_frame((0, 100), &cam, 0.0, None, 1.0)
            .is_err()
    );
    assert!(
        cap.plane_scale_for_full_frame((100, 100), &cam, 0.0, None, 0.5)
            .is_err()
    );
    assert!(
        cap.plane_scale_for_full_frame((100, 100), &cam, cam.position.z + 10.0, None, 1.0)
            .is_err()
    );
    let scale = cap
        .plane_scale_for_full_frame((1080, 1920), &cam, -200.0, None, 1.05)
        .expect("valid plane scale");
    assert!(scale > 0.0);
}

#[test]
fn run_planning_manifest_and_timing_error_paths() {
    let dir = tempfile::tempdir().expect("tempdir");
    let planner = CapabilitiesCompositorRunPlanning::new();
    let paths = CompositorRunPathsVO {
        source_path: dir.path().join("in.psd"),
        work_dir: dir.path().to_path_buf(),
        scene_tex_dir: dir.path().join("tex"),
        scripting_manifest_path: dir.path().join("scripting.json"),
        animator_manifest_path: dir.path().join("animator.json"),
    };
    // Missing files.
    assert!(planner.read_generated_manifests(&paths).is_err());

    // Invalid JSON.
    fs::write(&paths.scripting_manifest_path, "{bad json").expect("write");
    fs::write(&paths.animator_manifest_path, "{}").expect("write");
    assert!(planner.read_generated_manifests(&paths).is_err());

    // Missing 'layers' in scripting manifest.
    fs::write(&paths.scripting_manifest_path, "{}").expect("write");
    fs::write(
        &paths.animator_manifest_path,
        r#"{"total_frames":10,"layers":{}}"#,
    )
    .expect("write");
    assert!(planner.read_generated_manifests(&paths).is_err());

    // Missing 'total_frames' in animator manifest.
    fs::write(&paths.scripting_manifest_path, r#"{"layers":[]}"#).expect("write");
    fs::write(&paths.animator_manifest_path, r#"{"layers":{}}"#).expect("write");
    assert!(planner.read_generated_manifests(&paths).is_err());

    // Invalid declared_fps in validate_frame_timing.
    for bad_fps in [0.0, -24.0, f32::NAN] {
        let manifests = CompositorManifestsVO {
            scripting_layers: vec![],
            animator_layers: HashMap::new(),
            declared_total_frames: 10,
            declared_fps: bad_fps,
        };
        assert!(planner.validate_frame_timing(&manifests).is_err());
    }
}

#[test]
fn scene_assembly_assemble_scene_builds_valid_scene_and_propagates_errors() {
    let dir = tempfile::tempdir().expect("tempdir");
    let tex_dir = dir.path().join("tex");
    fs::create_dir_all(&tex_dir).expect("mkdir");
    let assembly = CapabilitiesCompositorSceneAssembly::new(
        std::sync::Arc::new(CapabilitiesDesignMockup::new()),
        std::sync::Arc::new(CapabilitiesCanvasMapping::new()),
    );
    let paths = CompositorRunPathsVO {
        source_path: dir.path().join("in.psd"),
        work_dir: dir.path().to_path_buf(),
        scene_tex_dir: tex_dir,
        scripting_manifest_path: dir.path().join("scripting.json"),
        animator_manifest_path: dir.path().join("animator.json"),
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
    let mapping = CanvasMapping::from_scene_bounds((128, 128), (64, 64), (0, 0), None);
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
        frame_mapping: mapping,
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

    // Invalid config (zero width) propagates scene.validate() error.
    let bad_config = psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config {
        width: 0,
        height: 128,
        ..Default::default()
    };
    assert!(
        assembly
            .assemble_scene(&paths, &manifests, &timing, &layout, &bad_config)
            .is_err()
    );
}

#[test]
fn frame_composition_build_scene_frame_with_layers_and_interaction_overlay() {
    use psd_compositor::CapabilitiesCompositorFrameComposition;
    use psd_compositor::contract_compositor_protocol::ICompositorFrameCompositionProtocol;
    use psd_compositor::taxonomy_compositor_scene_vo::{Scale3, SceneTransform};
    use psd_compositor::taxonomy_compositor_vo::CompositedSceneVO;

    let dir = tempfile::tempdir().expect("tempdir");
    let tex_dir = dir.path().join("tex");
    fs::create_dir_all(&tex_dir).expect("mkdir");
    let cursor_path = tex_dir.join("mouse-cursor.png");
    RgbaImage::from_pixel(8, 8, Rgba([255, 255, 255, 255]))
        .save(&cursor_path)
        .expect("save cursor");

    let mut bg = SceneLayer::new("bg", "BG", SceneLayerKind::Canvas, String::new()).expect("bg");
    bg.image_data = Some(RgbaImage::from_pixel(64, 64, Rgba([20, 20, 20, 255])));
    let mut canvas =
        SceneLayer::new("canvas", "Canvas", SceneLayerKind::Canvas, String::new()).expect("canvas");
    canvas.image_data = Some(RgbaImage::from_pixel(64, 64, Rgba([240, 240, 240, 255])));

    let mut mockup_layer =
        SceneLayer::new("layer_1", "Art", SceneLayerKind::Design, String::new()).expect("mockup");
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
        scripting_manifest_path: dir.path().join("s.json"),
        animator_manifest_path: dir.path().join("a.json"),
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
        doc_canvas_rect: mapping.document_rect,
        screen_transform,
        mapping,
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
    // Stack has background + canvas + design mockup layer (+ optional interaction overlay).
    assert!(frame.layers.len() >= 3);
}
