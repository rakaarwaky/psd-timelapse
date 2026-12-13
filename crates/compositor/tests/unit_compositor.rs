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
        ((10, 20, 110, 220), RgbaImage::new(100, 200)),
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
        ((0, 0, 100, 100), RgbaImage::new(100, 100)),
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
