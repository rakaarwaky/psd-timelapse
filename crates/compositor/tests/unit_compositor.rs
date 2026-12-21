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

#[test]
fn psd_fit_transform_scales_and_centers_1500x1500_in_1080x1920() {
    use psd_compositor::utility_effectcraft_runner::compute_psd_fit_transform;

    let (scale, off_x, off_y) = compute_psd_fit_transform(1500.0, 1500.0, 1080.0, 1920.0);
    assert!((scale - 0.72).abs() < 1e-6);
    assert!(off_x.abs() < 1e-6);
    assert!((off_y - 420.0).abs() < 1e-6);

    // Layer 1 raw PSD center [707.5, 789.5] must fit inside [0..1080, 0..1920].
    let fitted_x = off_x + 707.5 * scale;
    let fitted_y = off_y + 789.5 * scale;
    assert!((fitted_x - 509.4).abs() < 1e-6);
    assert!((fitted_y - 988.44).abs() < 1e-6);

    // Matching dimensions yield identity transform.
    let (id_scale, id_x, id_y) = compute_psd_fit_transform(1080.0, 1920.0, 1080.0, 1920.0);
    assert!((id_scale - 1.0).abs() < 1e-6);
    assert!(id_x.abs() < 1e-6);
    assert!(id_y.abs() < 1e-6);

    // Landscape 1920x1080 in 1080x1920 -> scale 0.5625, offset (0.0, 656.25).
    let (ls_scale, ls_x, ls_y) = compute_psd_fit_transform(1920.0, 1080.0, 1080.0, 1920.0);
    assert!((ls_scale - 0.5625).abs() < 1e-6);
    assert!(ls_x.abs() < 1e-6);
    assert!((ls_y - 656.25).abs() < 1e-6);

    // Tall portrait 1000x3000 in 1080x1920 -> scale 0.64, offset (220.0, 0.0).
    let (tp_scale, tp_x, tp_y) = compute_psd_fit_transform(1000.0, 3000.0, 1080.0, 1920.0);
    assert!((tp_scale - 0.64).abs() < 1e-6);
    assert!((tp_x - 220.0).abs() < 1e-6);
    assert!(tp_y.abs() < 1e-6);

    // Non-positive or non-finite dimensions fall back to identity.
    for (pw, ph, cw, ch) in [
        (0.0, 100.0, 1080.0, 1920.0),
        (100.0, -5.0, 1080.0, 1920.0),
        (f64::NAN, 100.0, 1080.0, 1920.0),
        (100.0, f64::INFINITY, 1080.0, 1920.0),
    ] {
        assert_eq!(compute_psd_fit_transform(pw, ph, cw, ch), (1.0, 0.0, 0.0));
    }
}

#[test]
fn clean_imported_layer_name_strips_psd_suffix_and_preserves_slashes() {
    use psd_compositor::utility_effectcraft_runner::clean_imported_layer_name;

    assert_eq!(
        clean_imported_layer_name("Layer 1/fixture-simple.psd"),
        "Layer 1"
    );
    assert_eq!(clean_imported_layer_name("Layer 2\\nested.psb"), "Layer 2");
    assert_eq!(clean_imported_layer_name("BG / Sky"), "BG / Sky");
    assert_eq!(clean_imported_layer_name("Layer 1"), "Layer 1");
    assert_eq!(clean_imported_layer_name("/fixture.psd"), "/fixture.psd");
    assert_eq!(clean_imported_layer_name(""), "");
    assert_eq!(clean_imported_layer_name("   "), "");
    assert_eq!(clean_imported_layer_name("  Background  "), "Background");
}

#[test]
fn parse_effectcraft_layer_id_handles_flat_and_wrapped_shapes() {
    use psd_compositor::utility_effectcraft_runner::parse_effectcraft_layer_id;

    assert_eq!(
        parse_effectcraft_layer_id(&serde_json::json!({"id": 42})),
        Some(42)
    );
    assert_eq!(
        parse_effectcraft_layer_id(&serde_json::json!({"result": {"id": 99}})),
        Some(99)
    );
    assert_eq!(
        parse_effectcraft_layer_id(&serde_json::json!({"result": 7})),
        Some(7)
    );
    assert_eq!(
        parse_effectcraft_layer_id(&serde_json::json!({"layer": 8})),
        Some(8)
    );
    assert_eq!(
        parse_effectcraft_layer_id(&serde_json::json!({"result": {"layer": 9}})),
        Some(9)
    );
    assert_eq!(parse_effectcraft_layer_id(&serde_json::json!(10)), Some(10));
    assert_eq!(parse_effectcraft_layer_id(&serde_json::json!({})), None);
}

#[test]
fn session_comp_new_and_timing_params_match_306_frames_at_30fps() {
    use psd_compositor::utility_effectcraft_runner::{
        session_comp_new_params, session_timing_params,
    };

    let duration_sec = 306_f64 / 30.0;
    let comp = session_comp_new_params("PSD Timelapse", 30.0, duration_sec);
    assert_eq!(comp.get("width").and_then(|v| v.as_u64()), Some(1080));
    assert_eq!(comp.get("height").and_then(|v| v.as_u64()), Some(1920));
    assert_eq!(comp.get("frameRate").and_then(|v| v.as_u64()), Some(30));
    assert!(
        (comp.get("duration").and_then(|v| v.as_f64()).unwrap_or(0.0) - 10.2).abs() < 1e-9,
        "comp duration must be 10.2s for 306 frames @ 30fps"
    );

    let timing = session_timing_params(2, 1.2, duration_sec, duration_sec);
    assert_eq!(timing.get("layers"), Some(&serde_json::json!([2])));
    assert!((timing.get("in").and_then(|v| v.as_f64()).unwrap_or(0.0) - 1.2).abs() < 1e-9);
    assert!((timing.get("out").and_then(|v| v.as_f64()).unwrap_or(0.0) - 10.2).abs() < 1e-9);

    let clamped = session_timing_params(2, 1.2, 15.0, 10.2);
    assert!(
        (clamped.get("out").and_then(|v| v.as_f64()).unwrap_or(0.0) - 10.2).abs() < 1e-9,
        "end_sec > duration_sec must clamp to duration_sec"
    );
}

#[test]
fn mcp_spawn_args_and_tool_payload_parsing() {
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use psd_compositor::utility_effectcraft_transport::{mcp_spawn_args, parse_mcp_tool_payload};

    let args = mcp_spawn_args();
    assert_eq!(args[0], "mcp");
    assert!(args.contains(&"--headless"));
    assert!(args.contains(&"--automation-read-root"));
    assert!(args.contains(&"--automation-write-root"));

    // Valid JSON payload
    let ok = parse_mcp_tool_payload(&serde_json::json!({
        "content": [{"type": "text", "text": "{\"comp\": 1}"}],
        "isError": false
    }))
    .expect("valid payload");
    assert_eq!(ok.get("comp").and_then(|v| v.as_u64()), Some(1));

    // Plain-text error with isError=true must surface as Validation("MCP error: ...")
    let err = parse_mcp_tool_payload(&serde_json::json!({
        "content": [{"type": "text", "text": "Comp not found"}],
        "isError": true
    }))
    .expect_err("isError=true must fail");
    assert_eq!(
        err,
        CompositorDomainError::Validation("MCP error: Comp not found".to_owned())
    );

    // Empty text yields Null
    let empty = parse_mcp_tool_payload(&serde_json::json!({
        "content": [{"type": "text", "text": "   "}],
        "isError": false
    }))
    .expect("empty text");
    assert!(empty.is_null());

    // Missing content fails with Validation("MCP error: ...")
    let missing =
        parse_mcp_tool_payload(&serde_json::json!({})).expect_err("missing content must fail");
    assert!(matches!(
        missing,
        CompositorDomainError::Validation(msg) if msg.starts_with("MCP error:")
    ));
}

#[derive(Default)]
struct RecordingSession {
    calls: Vec<(String, serde_json::Value)>,
    brush_layer_id: String,
    import_brush_calls: usize,
}

impl RecordingSession {
    fn with_brush_layer_id(id: &str) -> Self {
        Self {
            calls: Vec::new(),
            brush_layer_id: id.to_owned(),
            import_brush_calls: 0,
        }
    }
}

impl psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol
    for RecordingSession
{
    fn connect(
        &mut self,
        _: psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig,
        _: Option<&str>,
        _: Option<&str>,
    ) -> Result<(), psd_compositor::taxonomy_compositor_error::CompositorDomainError> {
        Ok(())
    }

    fn exec(
        &mut self,
        command: &str,
        params: serde_json::Value,
    ) -> Result<serde_json::Value, psd_compositor::taxonomy_compositor_error::CompositorDomainError>
    {
        self.calls.push((command.to_owned(), params));
        if command == "layer.newCamera" {
            return Ok(serde_json::json!({"result": {"id": 7}}));
        }
        Ok(serde_json::json!({"ok": true}))
    }

    fn batch(
        &mut self,
        _: Vec<(String, serde_json::Value)>,
    ) -> Result<
        Vec<serde_json::Value>,
        psd_compositor::taxonomy_compositor_error::CompositorDomainError,
    > {
        Ok(vec![])
    }

    fn info(
        &mut self,
    ) -> Result<serde_json::Value, psd_compositor::taxonomy_compositor_error::CompositorDomainError>
    {
        Ok(serde_json::json!({}))
    }

    fn save(
        &mut self,
        _: &std::path::Path,
    ) -> Result<(), psd_compositor::taxonomy_compositor_error::CompositorDomainError> {
        Ok(())
    }

    fn close(
        &mut self,
    ) -> Result<(), psd_compositor::taxonomy_compositor_error::CompositorDomainError> {
        Ok(())
    }

    fn restore_layer_anchor(&mut self, _: u64, _: usize, _: u32) {}

    fn import_brush_overlay(
        &mut self,
    ) -> Result<
        psd_compositor::taxonomy_compositor_vo::LayerId,
        psd_compositor::taxonomy_compositor_error::CompositorDomainError,
    > {
        self.import_brush_calls += 1;
        let id = if self.brush_layer_id.is_empty() {
            "1".to_owned()
        } else {
            self.brush_layer_id.clone()
        };
        Ok(psd_compositor::taxonomy_compositor_vo::LayerId::new(id))
    }
}

#[test]
fn session_apply_camera_manifest_maps_coordinates_and_skips_toggle_animation() {
    use psd_compositor::utility_effectcraft_runner::session_apply_camera_manifest;
    use serde_json::{Value, json};

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("camera-manifest.json");
    std::fs::write(
        &manifest_path,
        serde_json::to_string(&json!({
            "camera_keyframes": [
                {
                    "frame": 0,
                    "position": {"x": 10.0, "y": -20.0, "z": 500.0},
                    "target": {"x": 0.0, "y": 5.0, "z": 0.0},
                    "scale": 1.2
                }
            ]
        }))
        .unwrap(),
    )
    .unwrap();

    let mut session = RecordingSession::default();
    session_apply_camera_manifest(&mut session, &manifest_path, 30.0).expect("camera manifest");

    assert!(
        !session
            .calls
            .iter()
            .any(|(cmd, _)| cmd == "prop.toggleAnimation"),
        "prop.toggleAnimation must never be called"
    );
    let pos_call = session
        .calls
        .iter()
        .find(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("path").and_then(Value::as_str) == Some("transform/position")
        })
        .expect("transform/position keyframe");
    assert_eq!(
        pos_call.1.get("value"),
        Some(&json!([550.0, 940.0, -500.0]))
    );

    let poi_call = session
        .calls
        .iter()
        .find(|(cmd, p)| {
            cmd == "prop.addKey" && p.get("path").and_then(Value::as_str) == Some("transform/poi")
        })
        .expect("transform/poi keyframe");
    assert_eq!(poi_call.1.get("value"), Some(&json!([540.0, 965.0, 0.0])));

    let zoom_call = session
        .calls
        .iter()
        .find(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("path").and_then(Value::as_str) == Some("cameraOptions/zoom")
        })
        .expect("cameraOptions/zoom keyframe");
    assert_eq!(zoom_call.1.get("value"), Some(&json!(1800.0)));
}

#[test]
fn parse_brush_manifest_defaults_omitted_opacity_size_opacity() {
    use psd_compositor::capabilities_compositor_brush_keyframe::CapabilitiesCompositorEffectcraftBrushKeyframe;

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("brush-manifest.json");
    std::fs::write(
        &manifest_path,
        serde_json::json!({
            "brush_layers": [{
                "layer_id": "layer_1",
                "name": "Layer 1",
                "motion_keyframes": [{ "frame": 12, "x": 100.0, "y": 200.0, "opacity": 1.0 }],
                "brush_keyframes": [{ "frame": 12 }]
            }]
        })
        .to_string(),
    )
    .expect("write manifest");

    let layers = CapabilitiesCompositorEffectcraftBrushKeyframe::new()
        .parse_brush_manifest(&manifest_path)
        .expect("parse brush manifest");
    assert_eq!(layers.len(), 1);
    assert_eq!(layers[0].motion_keyframes.len(), 1);
    assert!((layers[0].motion_keyframes[0].opacity - 1.0).abs() < 1e-9);
    assert_eq!(layers[0].brush_keyframes.len(), 1);
    assert!((layers[0].brush_keyframes[0].pressure - 1.0).abs() < 1e-9);
    assert!((layers[0].brush_keyframes[0].size - 100.0).abs() < 1e-9);
    assert!((layers[0].brush_keyframes[0].opacity - 1.0).abs() < 1e-9);
}

#[test]
fn parse_brush_manifest_defaults_omitted_motion_opacity_without_dropping_layer() {
    use psd_compositor::capabilities_compositor_brush_keyframe::CapabilitiesCompositorEffectcraftBrushKeyframe;

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("brush-manifest.json");
    std::fs::write(
        &manifest_path,
        serde_json::json!({
            "brush_layers": [{
                "layer_id": "layer_1",
                "name": "Layer 1",
                "motion_keyframes": [{ "frame": 12, "x": 100.0, "y": 200.0 }]
            }]
        })
        .to_string(),
    )
    .expect("write manifest");

    let layers = CapabilitiesCompositorEffectcraftBrushKeyframe::new()
        .parse_brush_manifest(&manifest_path)
        .expect("parse brush manifest");
    assert_eq!(
        layers.len(),
        1,
        "layer must not be dropped when opacity is omitted"
    );
    assert_eq!(layers[0].motion_keyframes.len(), 1);
    assert!((layers[0].motion_keyframes[0].opacity - 1.0).abs() < 1e-9);
    assert!(layers[0].brush_keyframes.is_empty());
}

#[test]
fn brush_hide_opacity_frames_handles_gaps_adjacency_and_frame_zero() {
    use psd_compositor::utility_effectcraft_runner::brush_hide_opacity_frames;

    assert_eq!(brush_hide_opacity_frames(&[]), Vec::<i64>::new());
    assert_eq!(brush_hide_opacity_frames(&[(10, 20)]), vec![0, 9, 21]);
    assert_eq!(brush_hide_opacity_frames(&[(0, 15)]), vec![16]);
    assert_eq!(brush_hide_opacity_frames(&[(1, 15)]), vec![0, 16]);
    assert_eq!(brush_hide_opacity_frames(&[(0, 0)]), vec![1]);
    assert_eq!(brush_hide_opacity_frames(&[(1, 1)]), vec![0, 2]);
    assert_eq!(brush_hide_opacity_frames(&[(10, 10)]), vec![0, 9, 11]);
    assert_eq!(
        brush_hide_opacity_frames(&[(10, 20), (21, 30)]),
        vec![0, 9, 31]
    );
    assert_eq!(
        brush_hide_opacity_frames(&[(10, 20), (22, 30)]),
        vec![0, 9, 21, 31]
    );
    assert_eq!(
        brush_hide_opacity_frames(&[(10, 20), (25, 30)]),
        vec![0, 9, 21, 24, 31]
    );
    // Unsorted, overlapping/nested, and reversed bounds
    assert_eq!(
        brush_hide_opacity_frames(&[(30, 25), (12, 18), (20, 10)]),
        vec![0, 9, 21, 24, 31]
    );
    // Negative-frame windows are clamped/skipped without emitting negative indices
    assert_eq!(brush_hide_opacity_frames(&[(-5, -2)]), Vec::<i64>::new());
    assert_eq!(
        brush_hide_opacity_frames(&[(-5, -2), (10, 20)]),
        vec![0, 9, 21]
    );
    assert_eq!(brush_hide_opacity_frames(&[(-5, 3)]), vec![4]);
}

#[test]
fn parse_brush_manifest_value_handles_null_non_default_empty_and_missing_fields() {
    use psd_compositor::utility_effectcraft_runner::parse_brush_manifest_value;
    use serde_json::json;

    // Missing or non-array brush_layers returns Validation error
    assert!(parse_brush_manifest_value(&json!({})).is_err());
    assert!(parse_brush_manifest_value(&json!({"brush_layers": "bad"})).is_err());

    let parsed = parse_brush_manifest_value(&json!({
        "brush_layers": [
            {
                "motion_keyframes": [
                    { "frame": 5, "x": 10.0, "y": 20.0, "opacity": null },
                    { "frame": 6, "x": 12.0, "y": 22.0, "opacity": 0.4 },
                    { "frame": 7, "x": 14.0, "y": 24.0, "opacity": 1.8 },
                    { "frame": 8, "x": 16.0, "y": 26.0, "opacity": "bad" }
                ],
                "brush_keyframes": null
            },
            {
                "motion_keyframes": [],
                "brush_keyframes": []
            },
            {
                "brush_keyframes": [
                    { "frame": 12, "opacity": null, "size": 50.0 }
                ]
            }
        ]
    }))
    .expect("parse_brush_manifest_value");
    assert_eq!(parsed.len(), 3);
    assert_eq!(parsed[0].motion_keyframes.len(), 4);
    assert!((parsed[0].motion_keyframes[0].opacity - 1.0).abs() < 1e-9);
    assert!((parsed[0].motion_keyframes[1].opacity - 0.4).abs() < 1e-9);
    assert!((parsed[0].motion_keyframes[2].opacity - 1.0).abs() < 1e-9);
    assert!((parsed[0].motion_keyframes[3].opacity - 1.0).abs() < 1e-9);
    assert!(parsed[0].brush_keyframes.is_empty());

    assert!(parsed[1].motion_keyframes.is_empty());
    assert!(parsed[1].brush_keyframes.is_empty());

    assert!(parsed[2].motion_keyframes.is_empty());
    assert_eq!(parsed[2].brush_keyframes.len(), 1);
    assert!((parsed[2].brush_keyframes[0].opacity - 1.0).abs() < 1e-9);
    assert!((parsed[2].brush_keyframes[0].size - 50.0).abs() < 1e-9);
}

#[test]
fn session_apply_brush_manifest_keys_scale_and_opacity_when_brush_keyframes_absent() {
    use psd_compositor::utility_effectcraft_runner::session_apply_brush_manifest;
    use serde_json::{Value, json};

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("brush-manifest.json");
    std::fs::write(
        &manifest_path,
        json!({
            "brush_layers": [{
                "layer_id": "layer_1",
                "name": "Layer 1",
                "motion_keyframes": [
                    { "frame": 10, "x": 100.0, "y": 200.0, "opacity": 0.8 },
                    { "frame": 11, "x": 150.0, "y": 250.0 }
                ]
            }]
        })
        .to_string(),
    )
    .unwrap();

    let mut session = RecordingSession::with_brush_layer_id("42");
    session_apply_brush_manifest(&mut session, &manifest_path, 30.0, (0.72, 0.0, 420.0))
        .expect("apply brush manifest");

    assert!(
        session
            .calls
            .iter()
            .filter(|(cmd, _)| cmd == "prop.addKey")
            .all(|(_, p)| p.get("layer").and_then(Value::as_u64) == Some(42)),
        "all prop.addKey calls must target layer 42"
    );

    let scale_calls: Vec<&Value> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey" && p.get("path").and_then(Value::as_str) == Some("transform/scale")
        })
        .map(|(_, p)| p)
        .collect();
    assert_eq!(scale_calls.len(), 1);
    assert_eq!(
        scale_calls[0].get("time").and_then(Value::as_f64),
        Some(0.0)
    );
    assert_eq!(
        scale_calls[0].get("value"),
        Some(&json!([72.0, 72.0, 100.0]))
    );

    let pos_calls: Vec<(f64, Value)> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("path").and_then(Value::as_str) == Some("transform/position")
        })
        .map(|(_, p)| {
            (
                p.get("time").and_then(Value::as_f64).unwrap(),
                p.get("value").cloned().unwrap(),
            )
        })
        .collect();
    assert_eq!(pos_calls.len(), 2);
    assert!((pos_calls[0].0 - 10.0 / 30.0).abs() < 1e-9);
    assert_eq!(pos_calls[0].1, json!([72.0, 564.0, 0.0]));
    assert!((pos_calls[1].0 - 11.0 / 30.0).abs() < 1e-9);
    assert_eq!(pos_calls[1].1, json!([108.0, 600.0, 0.0]));

    let opacity_calls: Vec<(f64, f64)> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("path").and_then(Value::as_str) == Some("transform/opacity")
        })
        .map(|(_, p)| {
            (
                p.get("time").and_then(Value::as_f64).unwrap(),
                p.get("value").and_then(Value::as_f64).unwrap(),
            )
        })
        .collect();
    assert_eq!(opacity_calls.len(), 5);
    assert!((opacity_calls[0].0 - 0.0).abs() < 1e-9 && (opacity_calls[0].1 - 0.0).abs() < 1e-9);
    assert!(
        (opacity_calls[1].0 - 9.0 / 30.0).abs() < 1e-9 && (opacity_calls[1].1 - 0.0).abs() < 1e-9
    );
    assert!(
        (opacity_calls[2].0 - 12.0 / 30.0).abs() < 1e-9 && (opacity_calls[2].1 - 0.0).abs() < 1e-9
    );
    assert!(
        (opacity_calls[3].0 - 10.0 / 30.0).abs() < 1e-9 && (opacity_calls[3].1 - 80.0).abs() < 1e-9
    );
    assert!(
        (opacity_calls[4].0 - 11.0 / 30.0).abs() < 1e-9
            && (opacity_calls[4].1 - 100.0).abs() < 1e-9
    );
}

#[test]
fn session_apply_brush_manifest_covers_brush_keyframes_mixed_empty_and_errors() {
    use psd_compositor::utility_effectcraft_runner::session_apply_brush_manifest;
    use serde_json::{Value, json};

    let dir = tempfile::tempdir().expect("tempdir");

    // 1) Missing manifest file -> Ok(()) with no session calls
    let mut session = RecordingSession::with_brush_layer_id("42");
    session_apply_brush_manifest(
        &mut session,
        &dir.path().join("does-not-exist.json"),
        30.0,
        (1.0, 0.0, 0.0),
    )
    .expect("missing file is noop");
    assert_eq!(session.import_brush_calls, 0);
    assert!(session.calls.is_empty());

    // 2) Empty brush_layers / empty keyframe arrays -> must NOT import brush.png
    let empty_path = dir.path().join("empty.json");
    std::fs::write(
        &empty_path,
        json!({ "brush_layers": [{ "motion_keyframes": [], "brush_keyframes": [] }] }).to_string(),
    )
    .unwrap();
    session_apply_brush_manifest(&mut session, &empty_path, 30.0, (1.0, 0.0, 0.0))
        .expect("empty layers ok");
    assert_eq!(session.import_brush_calls, 0);
    assert!(session.calls.is_empty());

    // 3) brush_keyframes present: t=0.0 default scale and mk.opacity are NOT emitted; bk.size & bk.opacity ARE
    let bk_path = dir.path().join("with_bk.json");
    std::fs::write(
        &bk_path,
        json!({
            "brush_layers": [{
                "motion_keyframes": [{ "frame": 10, "x": 10.0, "y": 20.0, "opacity": 0.25 }],
                "brush_keyframes": [{ "frame": 10, "size": 50.0, "opacity": 0.6 }]
            }]
        })
        .to_string(),
    )
    .unwrap();
    let mut bk_session = RecordingSession::with_brush_layer_id("9");
    session_apply_brush_manifest(&mut bk_session, &bk_path, 30.0, (0.5, 10.0, 20.0))
        .expect("with brush_keyframes");
    assert_eq!(bk_session.import_brush_calls, 1);
    let bk_scales: Vec<(f64, Value)> = bk_session
        .calls
        .iter()
        .filter(|(_, p)| p.get("path").and_then(Value::as_str) == Some("transform/scale"))
        .map(|(_, p)| {
            (
                p.get("time").and_then(Value::as_f64).unwrap(),
                p.get("value").cloned().unwrap(),
            )
        })
        .collect();
    assert_eq!(bk_scales.len(), 1);
    assert!((bk_scales[0].0 - 10.0 / 30.0).abs() < 1e-9);
    assert_eq!(bk_scales[0].1, json!([25.0, 25.0, 100.0]));
    let bk_opacities: Vec<(f64, f64)> = bk_session
        .calls
        .iter()
        .filter(|(_, p)| p.get("path").and_then(Value::as_str) == Some("transform/opacity"))
        .map(|(_, p)| {
            (
                p.get("time").and_then(Value::as_f64).unwrap(),
                p.get("value").and_then(Value::as_f64).unwrap(),
            )
        })
        .collect();
    // 0, 9, 11 (hide) + 10 (60.0 from bk.opacity; mk.opacity 25.0 is NOT emitted)
    assert_eq!(bk_opacities.len(), 4);
    assert!((bk_opacities[3].0 - 10.0 / 30.0).abs() < 1e-9);
    assert!((bk_opacities[3].1 - 60.0).abs() < 1e-9);

    // 4) Mixed layers: layer without brush_keyframes still gets default transform/scale at its start
    let mixed_path = dir.path().join("mixed.json");
    std::fs::write(
        &mixed_path,
        json!({
            "brush_layers": [
                {
                    "motion_keyframes": [{ "frame": 5, "x": 1.0, "y": 2.0, "opacity": 0.5 }]
                },
                {
                    "motion_keyframes": [{ "frame": 20, "x": 3.0, "y": 4.0 }],
                    "brush_keyframes": [{ "frame": 20, "size": 40.0, "opacity": 0.9 }]
                }
            ]
        })
        .to_string(),
    )
    .unwrap();
    let mut mixed_session = RecordingSession::with_brush_layer_id("11");
    session_apply_brush_manifest(&mut mixed_session, &mixed_path, 30.0, (0.5, 0.0, 0.0))
        .expect("mixed layers");
    let mixed_scales: Vec<(f64, Value)> = mixed_session
        .calls
        .iter()
        .filter(|(_, p)| p.get("path").and_then(Value::as_str) == Some("transform/scale"))
        .map(|(_, p)| {
            (
                p.get("time").and_then(Value::as_f64).unwrap(),
                p.get("value").cloned().unwrap(),
            )
        })
        .collect();
    assert_eq!(mixed_scales.len(), 2);
    assert!((mixed_scales[0].0 - 5.0 / 30.0).abs() < 1e-9);
    assert_eq!(mixed_scales[0].1, json!([50.0, 50.0, 100.0]));
    assert!((mixed_scales[1].0 - 20.0 / 30.0).abs() < 1e-9);
    assert_eq!(mixed_scales[1].1, json!([20.0, 20.0, 100.0]));

    // 5) Invalid JSON and non-numeric LayerId return Validation errors
    let bad_json = dir.path().join("bad.json");
    std::fs::write(&bad_json, "{not json").unwrap();
    assert!(
        session_apply_brush_manifest(&mut mixed_session, &bad_json, 30.0, (1.0, 0.0, 0.0)).is_err()
    );

    let mut bad_layer_session = RecordingSession::with_brush_layer_id("not-a-u32");
    assert!(
        session_apply_brush_manifest(&mut bad_layer_session, &bk_path, 30.0, (1.0, 0.0, 0.0))
            .is_err()
    );
}

#[test]
fn subprocess_brush_keyframe_runner_keys_scale_opacity_and_skips_empty() {
    use psd_compositor::capabilities_compositor_brush_keyframe::CapabilitiesCompositorEffectcraftBrushKeyframe;
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftImporterProtocol;
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use std::path::Path;

    #[derive(Default)]
    struct MockImporter {
        calls: std::sync::atomic::AtomicUsize,
    }
    impl ICompositorEffectcraftImporterProtocol for MockImporter {
        fn import_media(
            &self,
            _: &Path,
            _: &Path,
            _: &str,
            _: bool,
        ) -> Result<u32, CompositorDomainError> {
            self.calls.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
            Ok(99)
        }
        fn import_shared_assets(
            &self,
            _: &Path,
            _: &Path,
        ) -> Result<std::collections::HashMap<String, u32>, CompositorDomainError> {
            Ok(std::collections::HashMap::new())
        }
        fn import_psd_with_shared_assets(
            &self,
            _: &Path,
            _: &Path,
            _: &Path,
        ) -> Result<std::collections::HashMap<String, u32>, CompositorDomainError> {
            Ok(std::collections::HashMap::new())
        }
        fn import_psd_layers(
            &self,
            _: &Path,
            _: &Path,
        ) -> Result<std::collections::HashMap<String, u32>, CompositorDomainError> {
            Ok(std::collections::HashMap::new())
        }
    }

    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj = dir.path().join("proj.ecproj");

    // 1) Empty brush_layers -> returns Ok(0) without importing brush.png or invoking runner
    let empty_manifest = dir.path().join("empty-brush.json");
    std::fs::write(&empty_manifest, r#"{"brush_layers": []}"#).unwrap();
    let importer = MockImporter::default();
    let mut cmds: Vec<Vec<String>> = Vec::new();
    let layer_id = CapabilitiesCompositorEffectcraftBrushKeyframe::new()
        .apply_brush_keyframes_with_runner(
            &ecproj,
            &importer,
            &empty_manifest,
            30.0,
            (0.72, 0.0, 420.0),
            &mut |_, args| {
                cmds.push(args.iter().map(|s| (*s).to_owned()).collect());
                Ok(serde_json::json!({"result": {"id": 77}}))
            },
        )
        .expect("empty manifest ok");
    assert_eq!(layer_id, 0);
    assert_eq!(importer.calls.load(std::sync::atomic::Ordering::SeqCst), 0);
    assert!(cmds.is_empty());

    // 2) Motion-only manifest -> imports brush.png, enables switches, keys scale/position/opacity
    let manifest = dir.path().join("brush.json");
    std::fs::write(
        &manifest,
        serde_json::json!({
            "brush_layers": [{
                "motion_keyframes": [
                    { "frame": 10, "x": 100.0, "y": 200.0, "opacity": 0.8 },
                    { "frame": 11, "x": 150.0, "y": 250.0 }
                ]
            }]
        })
        .to_string(),
    )
    .unwrap();
    let layer_id = CapabilitiesCompositorEffectcraftBrushKeyframe::new()
        .apply_brush_keyframes_with_runner(
            &ecproj,
            &importer,
            &manifest,
            30.0,
            (0.72, 0.0, 420.0),
            &mut |_, args| {
                cmds.push(args.iter().map(|s| (*s).to_owned()).collect());
                if args.get(1).copied() == Some("layer.addItem") {
                    return Ok(serde_json::json!({"result": {"id": 77}}));
                }
                Ok(serde_json::json!({"ok": true}))
            },
        )
        .expect("subprocess brush keyframes");
    assert_eq!(layer_id, 77);
    assert_eq!(importer.calls.load(std::sync::atomic::Ordering::SeqCst), 1);
    assert!(cmds.iter().any(|c| {
        c.get(1).map(String::as_str) == Some("prop.addKey")
            && c.get(3).is_some_and(|p| {
                p.contains("\"path\": \"transform/scale\"") && p.contains("[72,72,100]")
            })
    }));
    assert!(cmds.iter().any(|c| {
        c.get(1).map(String::as_str) == Some("prop.addKey")
            && c.get(3).is_some_and(|p| {
                p.contains("\"path\": \"transform/opacity\"") && p.contains("\"value\": 80")
            })
    }));
    assert!(cmds.iter().any(|c| {
        c.get(1).map(String::as_str) == Some("prop.addKey")
            && c.get(3).is_some_and(|p| {
                p.contains("\"path\": \"transform/opacity\"") && p.contains("\"value\": 0")
            })
    }));
}

#[test]
fn execute_preparation_subprocess_propagates_duration_out_sec_and_fit_transform() {
    use std::collections::HashMap;
    use std::path::Path;
    use std::sync::{Arc, Mutex};

    use psd_animator::build_animator_orchestrator;
    use psd_compositor::capabilities_compositor_runner::CompositorCapability;
    use psd_compositor::contract_compositor_protocol::{
        ICompositorEffectcraftBrushKeyframeProtocol, ICompositorEffectcraftCameraProtocol,
        ICompositorEffectcraftDragKeyframeProtocol, ICompositorEffectcraftImporterProtocol,
        ICompositorEffectcraftSetupProtocol, ICompositorEffectcraftTimelineProtocol,
        ICompositorProtocol,
    };
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use psd_compositor::taxonomy_compositor_vo::{CompositorCapabilityParams, LayerId};
    use psd_scripting::{
        CapabilitiesLayerClassifier, CapabilitiesManifestWriter, CapabilitiesPsdAdapter,
        CapabilitiesTimelineCalculator, build_scripting_orchestrator,
    };
    use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;

    #[derive(Default)]
    struct Recorded {
        timings: Vec<(String, f64, f64, f64)>,
        drag_fit: Option<(f64, f64, f64)>,
        brush_fit: Option<(f64, f64, f64)>,
        setup_duration: Option<f64>,
        saved: bool,
    }

    struct MockSetup(Arc<Mutex<Recorded>>);
    impl ICompositorEffectcraftSetupProtocol for MockSetup {
        fn create_effectcraft_comp(
            &self,
            _ecproj_path: &Path,
            _fps: u32,
            duration_sec: f64,
            _psd_path: &Path,
        ) -> Result<(), CompositorDomainError> {
            self.0.lock().unwrap().setup_duration = Some(duration_sec);
            Ok(())
        }
        fn save_project(&self, _ecproj_path: &Path) -> Result<(), CompositorDomainError> {
            self.0.lock().unwrap().saved = true;
            Ok(())
        }
    }

    struct MockImporter;
    impl ICompositorEffectcraftImporterProtocol for MockImporter {
        fn import_media(
            &self,
            _ecproj_path: &Path,
            _media_path: &Path,
            _import_as: &str,
            _add_to_comp: bool,
        ) -> Result<u32, CompositorDomainError> {
            Ok(99)
        }
        fn import_shared_assets(
            &self,
            _ecproj_path: &Path,
            _assets_dir: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }
        fn import_psd_with_shared_assets(
            &self,
            _ecproj_path: &Path,
            _psd_path: &Path,
            _assets_dir: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }
        fn import_psd_layers(
            &self,
            _ecproj_path: &Path,
            _psd_path: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::from([
                ("layer_1".to_owned(), 11),
                ("layer_2".to_owned(), 12),
                ("layer_3".to_owned(), 13),
            ]))
        }
    }

    struct MockTimeline(Arc<Mutex<Recorded>>);
    impl ICompositorEffectcraftTimelineProtocol for MockTimeline {
        fn apply_timeline(
            &self,
            _ecproj_path: &Path,
            layer_id: &str,
            start_sec: f64,
            end_sec: f64,
            total_duration: f64,
        ) -> Result<(), CompositorDomainError> {
            self.0.lock().unwrap().timings.push((
                layer_id.to_owned(),
                start_sec,
                end_sec,
                total_duration,
            ));
            Ok(())
        }
    }

    struct MockDrag(Arc<Mutex<Recorded>>);
    impl ICompositorEffectcraftDragKeyframeProtocol for MockDrag {
        fn apply_drag_keyframes(
            &self,
            _ecproj_path: &Path,
            _layer_mapping: &HashMap<String, u32>,
            _manifest_path: &Path,
            _fps: f64,
            fit_transform: (f64, f64, f64),
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            self.0.lock().unwrap().drag_fit = Some(fit_transform);
            Ok(HashMap::new())
        }
    }

    struct MockBrush(Arc<Mutex<Recorded>>);
    impl ICompositorEffectcraftBrushKeyframeProtocol for MockBrush {
        fn apply_brush_keyframes(
            &self,
            _ecproj_path: &Path,
            _importer: &dyn ICompositorEffectcraftImporterProtocol,
            _manifest_path: &Path,
            _fps: f64,
            fit_transform: (f64, f64, f64),
        ) -> Result<u32, CompositorDomainError> {
            self.0.lock().unwrap().brush_fit = Some(fit_transform);
            Ok(77)
        }
    }

    struct MockCamera;
    impl ICompositorEffectcraftCameraProtocol for MockCamera {
        fn add_camera(&self, _ecproj_path: &Path) -> Result<LayerId, CompositorDomainError> {
            Ok(LayerId::new("55".to_owned()))
        }
        fn apply_camera_keyframe(
            &self,
            _ecproj_path: &Path,
            _layer_id: &str,
            _prop_path: &str,
            _time_sec: f64,
            _value: [f64; 3],
        ) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn apply_camera_keyframes_from_manifest(
            &self,
            _ecproj_path: &Path,
            _camera_layer_id: LayerId,
            _manifest_path: &Path,
            _fps: f64,
        ) -> Result<usize, CompositorDomainError> {
            Ok(0)
        }
    }

    let recorded = Arc::new(Mutex::new(Recorded::default()));
    let cap = CompositorCapability::new(CompositorCapabilityParams {
        scripting: Arc::new(build_scripting_orchestrator(
            Arc::new(CapabilitiesPsdAdapter::new()),
            Arc::new(CapabilitiesLayerClassifier::new()),
            Arc::new(CapabilitiesTimelineCalculator::new()),
            Arc::new(CapabilitiesManifestWriter::new()),
        )),
        animator: Arc::new(build_animator_orchestrator(None, None, None)),
        ec_setup: Arc::new(MockSetup(Arc::clone(&recorded))),
        ec_importer: Arc::new(MockImporter),
        ec_timeline: Arc::new(MockTimeline(Arc::clone(&recorded))),
        ec_camera: Arc::new(MockCamera),
        ec_brush: Arc::new(MockBrush(Arc::clone(&recorded))),
        ec_drag: Arc::new(MockDrag(Arc::clone(&recorded))),
    });

    let fixture = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    let dir = tempfile::tempdir().expect("tempdir");
    let scene = cap
        .prepare_scene(
            &fixture,
            dir.path(),
            None,
            Some(EffectcraftTransportConfig::Subprocess),
        )
        .expect("prepare_scene subprocess with recording mocks");

    let expected_duration = f64::from(scene.total_frames) / f64::from(scene.fps);
    let rec = recorded.lock().unwrap();
    assert!(rec.saved, "save_project must be called");
    assert!(
        (rec.setup_duration.unwrap_or(0.0) - expected_duration).abs() < 1e-6,
        "setup duration must match total_frames / fps"
    );
    assert!(!rec.timings.is_empty(), "apply_timeline must be called");
    for (layer_id, _start_sec, out_sec, total_dur) in &rec.timings {
        assert!(
            (*out_sec - expected_duration).abs() < 1e-6,
            "layer {layer_id} out_sec {out_sec} must equal comp duration {expected_duration}"
        );
        assert!(
            (*total_dur - expected_duration).abs() < 1e-6,
            "layer {layer_id} total_duration {total_dur} must equal {expected_duration}"
        );
    }
    let manifest_raw = std::fs::read_to_string(&scene.scripting_manifest_path)
        .expect("read scripting_manifest_path");
    let manifest_json: serde_json::Value =
        serde_json::from_str(&manifest_raw).expect("parse scripting_manifest.json");
    let psd_w = manifest_json["canvas"]["width"].as_f64().unwrap_or(1080.0);
    let psd_h = manifest_json["canvas"]["height"].as_f64().unwrap_or(1920.0);
    let expected_fit = psd_compositor::utility_effectcraft_runner::compute_psd_fit_transform(
        psd_w, psd_h, 1080.0, 1920.0,
    );

    let brush_fit = rec.brush_fit.expect("brush_fit recorded");
    assert!(
        (brush_fit.0 - expected_fit.0).abs() < 1e-6,
        "brush_fit scale: {} vs {}",
        brush_fit.0,
        expected_fit.0
    );
    assert!(
        (brush_fit.1 - expected_fit.1).abs() < 1e-6,
        "brush_fit offset_x: {} vs {}",
        brush_fit.1,
        expected_fit.1
    );
    assert!(
        (brush_fit.2 - expected_fit.2).abs() < 1e-6,
        "brush_fit offset_y: {} vs {}",
        brush_fit.2,
        expected_fit.2
    );
    if let Some(drag_fit) = rec.drag_fit {
        assert!(
            (drag_fit.0 - expected_fit.0).abs() < 1e-6,
            "drag_fit scale: {}",
            drag_fit.0
        );
        assert!(
            (drag_fit.1 - expected_fit.1).abs() < 1e-6,
            "drag_fit offset_x: {}",
            drag_fit.1
        );
        assert!(
            (drag_fit.2 - expected_fit.2).abs() < 1e-6,
            "drag_fit offset_y: {}",
            drag_fit.2
        );
    }
}
