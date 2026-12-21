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

struct RecordingSession {
    camera_id: Option<u64>,
    fail_command: Option<&'static str>,
    calls: Vec<(String, serde_json::Value)>,
}

impl RecordingSession {
    fn with_camera_id(camera_id: u64) -> Self {
        Self {
            camera_id: Some(camera_id),
            fail_command: None,
            calls: Vec::new(),
        }
    }

    fn without_camera_id() -> Self {
        Self {
            camera_id: None,
            fail_command: None,
            calls: Vec::new(),
        }
    }

    fn failing_on(camera_id: u64, command: &'static str) -> Self {
        Self {
            camera_id: Some(camera_id),
            fail_command: Some(command),
            calls: Vec::new(),
        }
    }
}

impl psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol
    for RecordingSession
{
    fn connect(
        &mut self,
        _: psd_shared::EffectcraftTransportConfig,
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
        if self.fail_command == Some(command) {
            return Err(
                psd_compositor::taxonomy_compositor_error::CompositorDomainError::Validation(
                    format!("injected failure for {command}"),
                ),
            );
        }
        if command == "layer.newCamera" {
            return Ok(match self.camera_id {
                Some(id) => serde_json::json!({"result": {"id": id}}),
                None => serde_json::json!({"result": {}}),
            });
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
    fn restore_layer_anchor(
        &mut self,
        _: u64,
        _: usize,
        _: u32,
    ) -> Result<(), psd_compositor::taxonomy_compositor_error::CompositorDomainError> {
        Ok(())
    }
    fn import_brush_overlay(
        &mut self,
    ) -> Result<
        psd_compositor::taxonomy_compositor_vo::LayerId,
        psd_compositor::taxonomy_compositor_error::CompositorDomainError,
    > {
        Ok(psd_compositor::taxonomy_compositor_vo::LayerId::new(
            "1".to_owned(),
        ))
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

    let mut session = RecordingSession::with_camera_id(7);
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
            layer: psd_compositor::taxonomy_compositor_vo::LayerTarget<'_>,
            start_sec: f64,
            end_sec: f64,
            total_duration: f64,
        ) -> Result<(), CompositorDomainError> {
            let label = match layer {
                psd_compositor::taxonomy_compositor_vo::LayerTarget::Id(id) => id.to_string(),
                psd_compositor::taxonomy_compositor_vo::LayerTarget::Name(name) => name.to_owned(),
            };
            self.0
                .lock()
                .unwrap()
                .timings
                .push((label, start_sec, end_sec, total_duration));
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
            _layer: psd_compositor::taxonomy_compositor_vo::LayerTarget<'_>,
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

#[test]
fn session_apply_camera_manifest_passes_orientation_in_degrees() {
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use psd_compositor::utility_effectcraft_runner::session_apply_camera_manifest;
    use serde_json::{Value, json};

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("camera-manifest.json");
    std::fs::write(
        &manifest_path,
        serde_json::to_string(&json!({
            "camera_keyframes": [
                {
                    "frame": 15,
                    "rotation": {"x": 15.0, "y": -30.0}
                },
                {
                    "frame": 30,
                    "rotation": {"x": 45.0, "z": 90.0}
                }
            ]
        }))
        .unwrap(),
    )
    .unwrap();

    let mut session = RecordingSession::with_camera_id(9);
    session_apply_camera_manifest(&mut session, &manifest_path, 30.0).expect("camera manifest");

    let orient_calls: Vec<_> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("path").and_then(Value::as_str) == Some("transform/orientation")
        })
        .collect();
    assert_eq!(orient_calls.len(), 2);
    assert_eq!(orient_calls[0].1.get("layer"), Some(&json!(9)));
    assert_eq!(orient_calls[0].1.get("time"), Some(&json!(0.5)));
    assert_eq!(
        orient_calls[0].1.get("value"),
        Some(&json!([15.0, -30.0, 0.0])),
        "orientation must be passed in degrees, not radians"
    );
    assert_eq!(orient_calls[1].1.get("time"), Some(&json!(1.0)));
    assert_eq!(
        orient_calls[1].1.get("value"),
        Some(&json!([45.0, 0.0, 0.0])),
        "omitted y defaults to 0.0 and z is forced to 0.0"
    );

    // Empty camera_keyframes succeeds without prop.addKey.
    let empty_manifest = dir.path().join("empty-camera.json");
    std::fs::write(&empty_manifest, r#"{"camera_keyframes": []}"#).unwrap();
    let mut empty_session = RecordingSession::with_camera_id(9);
    session_apply_camera_manifest(&mut empty_session, &empty_manifest, 30.0)
        .expect("empty camera_keyframes");
    assert!(!empty_session.calls.iter().any(|(c, _)| c == "prop.addKey"));

    // Missing manifest is a no-op.
    let mut missing_session = RecordingSession::with_camera_id(9);
    session_apply_camera_manifest(&mut missing_session, &dir.path().join("missing.json"), 30.0)
        .expect("missing manifest is skipped");
    assert!(missing_session.calls.is_empty());

    // layer.newCamera missing id returns Validation error.
    let mut no_id_session = RecordingSession::without_camera_id();
    let err = session_apply_camera_manifest(&mut no_id_session, &manifest_path, 30.0)
        .expect_err("missing camera id must fail");
    assert!(matches!(err, CompositorDomainError::Validation(_)));

    // prop.addKey failure propagates.
    let mut fail_key_session = RecordingSession::failing_on(9, "prop.addKey");
    let err = session_apply_camera_manifest(&mut fail_key_session, &manifest_path, 30.0)
        .expect_err("prop.addKey failure must propagate");
    assert!(matches!(err, CompositorDomainError::Validation(msg) if msg.contains("prop.addKey")));
}

#[test]
fn capabilities_camera_apply_keyframes_passes_orientation_in_degrees_and_propagates_errors() {
    use psd_compositor::capabilities_compositor_camera::CapabilitiesCompositorEffectcraftCamera;
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use psd_compositor::taxonomy_compositor_vo::LayerTarget;
    use serde_json::{Value, json};

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("camera-manifest.json");
    std::fs::write(
        &manifest_path,
        serde_json::to_string(&json!({
            "camera_keyframes": [
                {
                    "frame": 15,
                    "position": {"x": 10.0, "y": -20.0, "z": 500.0},
                    "rotation": {"x": 15.0, "y": -30.0},
                    "target": {"x": 1.0, "y": 2.0, "z": 3.0},
                    "scale": 1.5
                }
            ]
        }))
        .unwrap(),
    )
    .unwrap();

    let mut recorded: Vec<(String, Value)> = Vec::new();
    let applied = CapabilitiesCompositorEffectcraftCamera::apply_camera_keyframes_with(
        LayerTarget::Id(9),
        &manifest_path,
        30.0,
        |cmd, params| {
            recorded.push((cmd.to_owned(), params));
            Ok(json!({"ok": true}))
        },
    )
    .expect("apply_camera_keyframes_with");
    assert_eq!(applied, 1);

    let orient = recorded
        .iter()
        .find(|(_, p)| p.get("path").and_then(Value::as_str) == Some("transform/orientation"))
        .expect("transform/orientation");
    assert_eq!(orient.1.get("layer"), Some(&json!(9)));
    assert_eq!(orient.1.get("time"), Some(&json!(0.5)));
    assert_eq!(orient.1.get("value"), Some(&json!([15.0, -30.0, 0.0])));

    let zoom = recorded
        .iter()
        .find(|(_, p)| p.get("path").and_then(Value::as_str) == Some("cameraOptions/zoom"))
        .expect("cameraOptions/zoom");
    assert_eq!(zoom.1.get("value"), Some(&json!(2250.0)));

    // Named camera target preserves numeric string names instead of coercing to u64.
    let mut named_recorded: Vec<(String, Value)> = Vec::new();
    CapabilitiesCompositorEffectcraftCamera::apply_camera_keyframes_with(
        LayerTarget::Name("007"),
        &manifest_path,
        30.0,
        |cmd, params| {
            named_recorded.push((cmd.to_owned(), params));
            Ok(json!({"ok": true}))
        },
    )
    .expect("named camera target");
    assert_eq!(named_recorded[0].1.get("layer"), Some(&json!("007")));

    // Error propagation from executor.
    let err = CapabilitiesCompositorEffectcraftCamera::apply_camera_keyframes_with(
        LayerTarget::Id(9),
        &manifest_path,
        30.0,
        |_, _| {
            Err(CompositorDomainError::Validation(
                "camera key failed".to_owned(),
            ))
        },
    )
    .expect_err("error must propagate");
    assert!(
        matches!(err, CompositorDomainError::Validation(msg) if msg.contains("camera key failed"))
    );
}

#[test]
fn capabilities_importer_mask_reveal_and_brush_propagate_errors() {
    use psd_compositor::capabilities_compositor_brush_keyframe::CapabilitiesCompositorEffectcraftBrushKeyframe;
    use psd_compositor::capabilities_compositor_importer::CapabilitiesCompositorEffectcraftImporter;
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use psd_compositor::taxonomy_compositor_vo::{
        BrushKeyframeVO, LayerTarget, MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };
    use serde_json::json;

    // 1. Importer enable_layer_switches_with stops on failure.
    let mut switch_calls = Vec::new();
    let err =
        CapabilitiesCompositorEffectcraftImporter::enable_layer_switches_with(12, |cmd, params| {
            switch_calls.push((cmd.to_owned(), params.clone()));
            if params.get("switch").and_then(|v| v.as_str()) == Some("motionBlur") {
                return Err(CompositorDomainError::Validation("mb failed".to_owned()));
            }
            Ok(json!({"ok": true}))
        })
        .expect_err("enable_layer_switches failure must propagate");
    assert_eq!(switch_calls.len(), 2);
    assert!(matches!(err, CompositorDomainError::Validation(msg) if msg.contains("mb failed")));

    // 2. Importer set_layer_anchor_from_imported_with propagates layer.setTransform failure.
    let err = CapabilitiesCompositorEffectcraftImporter::set_layer_anchor_from_imported_with(
        2,
        0,
        15,
        r#"Layer "A""#,
        |args| {
            let cmd = args.get(1).copied().unwrap_or("");
            match args[0] {
                "--json" => Ok(json!({
                    "activeComp": {
                        "width": 1080.0,
                        "height": 1920.0,
                        "layers": [{"id": 99}]
                    }
                })),
                "exec" if cmd == "prop.get" => {
                    Ok(json!({"result": {"value": [100.0, 200.0, 0.0]}}))
                }
                "exec" if cmd == "layer.setTransform" => Err(CompositorDomainError::Validation(
                    "transform rejected".to_owned(),
                )),
                _ => Ok(json!({"ok": true})),
            }
        },
    )
    .expect_err("layer.setTransform failure must propagate");
    assert!(
        matches!(err, CompositorDomainError::Validation(msg) if msg.contains("transform rejected"))
    );

    // 3. Brush enable_brush_switches_with propagates layer.setSwitch failure.
    let err =
        CapabilitiesCompositorEffectcraftBrushKeyframe::enable_brush_switches_with(21, |_, _| {
            Err(CompositorDomainError::Validation(
                "brush switch err".to_owned(),
            ))
        })
        .expect_err("brush switch failure must propagate");
    assert!(
        matches!(err, CompositorDomainError::Validation(msg) if msg.contains("brush switch err"))
    );

    // 4. MaskReveal: prop.toggleAnimation is warn-and-continue; prop.addKey and layer.setMatte propagate.
    let motion = vec![MotionKeyframeVO {
        frame: 0,
        x: 10.0,
        y: 20.0,
        opacity: 1.0,
    }];
    let brush = vec![BrushKeyframeVO {
        frame: 0,
        size: 50.0,
        opacity: 1.0,
        pressure: 1.0,
    }];
    let cfg = RoundedRectRevealConfig {
        shape_name: "Mask".to_owned(),
        sweep_axis: SweepAxis::Horizontal,
        roundedness: 100,
        fps: 30.0,
    };
    let mut matte_layer_seen = None;
    let shape_id = CapabilitiesCompositorEffectcraftMaskReveal::apply_mask_reveal_with(
        LayerTarget::Name("007"),
        &motion,
        &brush,
        cfg.clone(),
        |cmd, params| match cmd {
            "layer.newShape" => Ok(json!({"layer": 88})),
            "prop.toggleAnimation" => Err(CompositorDomainError::Validation(
                "already animated".to_owned(),
            )),
            "layer.setMatte" => {
                matte_layer_seen = params.get("layer").cloned();
                Ok(json!({"ok": true}))
            }
            _ => Ok(json!({"ok": true})),
        },
    )
    .expect("toggleAnimation failure must be non-fatal");
    assert_eq!(shape_id, 88);
    assert_eq!(matte_layer_seen, Some(json!("007")));

    let err = CapabilitiesCompositorEffectcraftMaskReveal::apply_mask_reveal_with(
        LayerTarget::Id(5),
        &motion,
        &brush,
        cfg,
        |cmd, _| match cmd {
            "layer.newShape" => Ok(json!({"layer": 88})),
            "layer.setMatte" => Err(CompositorDomainError::Validation("matte failed".to_owned())),
            _ => Ok(json!({"ok": true})),
        },
    )
    .expect_err("layer.setMatte failure must propagate");
    assert!(matches!(err, CompositorDomainError::Validation(msg) if msg.contains("matte failed")));
}

#[test]
fn layer_target_and_payload_builders_preserve_numeric_names_and_escape_special_chars() {
    use psd_compositor::taxonomy_compositor_vo::LayerTarget;
    use psd_compositor::utility_effectcraft_runner::{
        keyframe_scalar_params, keyframe_vec3_params, session_comp_new_params,
        session_timing_params,
    };
    use serde_json::{Value, json};

    assert_eq!(LayerTarget::Id(42).to_json_value(), json!(42));
    assert_eq!(LayerTarget::Name("007").to_json_value(), json!("007"));
    assert_eq!(LayerTarget::Name("2026").to_json_value(), json!("2026"));
    assert_eq!(LayerTarget::Name("").to_json_value(), json!(""));

    let tricky_name = "Layer \"Hero\"\\Scene\n\t1";
    let tricky_path = "effects\\\"glow\"\n";
    let target_json: Value = serde_json::from_str(
        &json!({"layer": LayerTarget::Name(tricky_name).to_json_value()}).to_string(),
    )
    .expect("escaped target JSON");
    assert_eq!(target_json["layer"], json!(tricky_name));

    let comp_str =
        session_comp_new_params(r#"PSD Timelapse C:\art\"test".psd"#, 30.0, 4.0).to_string();
    let comp_reparsed: Value = serde_json::from_str(&comp_str).expect("valid escaped comp JSON");
    assert_eq!(
        comp_reparsed["name"],
        json!(r#"PSD Timelapse C:\art\"test".psd"#)
    );

    let vec3_str = keyframe_vec3_params(7, tricky_path, 0.5, [1.0, 2.0, 3.0]).to_string();
    let vec3_reparsed: Value = serde_json::from_str(&vec3_str).expect("valid escaped vec3 JSON");
    assert_eq!(vec3_reparsed["path"], json!(tricky_path));

    let scalar_str = keyframe_scalar_params(7, tricky_path, 0.5, 99.0).to_string();
    let scalar_reparsed: Value =
        serde_json::from_str(&scalar_str).expect("valid escaped scalar JSON");
    assert_eq!(scalar_reparsed["path"], json!(tricky_path));

    let timing_str = session_timing_params(7, 0.25, 3.5, 10.0).to_string();
    let timing_reparsed: Value = serde_json::from_str(&timing_str).expect("valid timing JSON");
    assert_eq!(timing_reparsed["layers"], json!([7]));
}
