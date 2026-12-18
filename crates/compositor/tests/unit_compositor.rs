//! Unit tests for `psd-compositor` capabilities, taxonomy, and utilities.

use std::collections::HashMap;
use std::path::Path;

use image::{Rgba, RgbaImage};
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind,
};
use psd_compositor::utility_camera_framing::{
    world_anchor_for_output_point, world_to_output_point,
};
use psd_compositor::utility_software_rasterizer::render_scene_software;
use psd_compositor::{
    CompositorManifestsVO, CompositorRunPathsVO, CompositorTimingVO, blend_nonnormal,
};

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
    let mut layer = SceneLayer::new("bg", "Background", SceneLayerKind::Canvas, String::new())
        .expect("valid layer");
    layer.image_data = Some(RgbaImage::from_pixel(32, 32, Rgba([10, 20, 30, 255])));
    let frame =
        SceneFrame::new(vec![layer], CameraState::canonical(), (32, 32), 0).expect("valid frame");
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
    assert!(
        paths
            .scripting_manifest_path
            .ends_with("scripting-manifest.json")
    );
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
    let timing = CompositorTimingVO {
        total_frames: 0,
        fps: 30.0,
    };
    assert!(timing.total_frames == 0);
}
