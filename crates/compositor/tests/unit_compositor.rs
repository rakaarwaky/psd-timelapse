//! Unit tests for compositor scene and session utilities.

use std::collections::HashMap;
use std::path::Path;

/// Minimal typed scripting-manifest layer entry for unit tests.
fn manifest_layer(id: &str, name: &str) -> psd_scripting::LayerManifest {
    psd_scripting::LayerManifest {
        id: id.to_owned(),
        name: name.to_owned(),
        bounds: psd_shared::taxonomy_common_vo::Rect2D::default(),
        visible: true,
        sequence_folder: String::new(),
        animation_type: psd_shared::taxonomy_common_vo::AnimationTypeVO::None,
        motion: String::new(),
        source_direction: String::new(),
        visible_range: (0, 0),
        duration: 0.0,
        clip_duration: 0.0,
        blend_mode: "normal".to_owned(),
        mask_texture_path: None,
    }
}

#[test]
fn psd_fit_transform_scales_and_centers_1500x1500_in_1080x1920() {
    use psd_shared::utility_common_canvas::fit_canvas;

    let (scale, off_x, off_y) = fit_canvas((1500.0, 1500.0), (1080.0, 1920.0));
    assert!((scale - 0.72).abs() < 1e-6);
    assert!(off_x.abs() < 1e-6);
    assert!((off_y - 420.0).abs() < 1e-6);

    // Layer 1 raw PSD center [707.5, 789.5] must fit inside [0..1080, 0..1920].
    let fitted_x = off_x + 707.5 * scale;
    let fitted_y = off_y + 789.5 * scale;
    assert!((fitted_x - 509.4).abs() < 1e-6);
    assert!((fitted_y - 988.44).abs() < 1e-6);

    // Matching dimensions yield identity transform.
    let (id_scale, id_x, id_y) = fit_canvas((1080.0, 1920.0), (1080.0, 1920.0));
    assert!((id_scale - 1.0).abs() < 1e-6);
    assert!(id_x.abs() < 1e-6);
    assert!(id_y.abs() < 1e-6);

    // Landscape 1920x1080 in 1080x1920 -> scale 0.5625, offset (0.0, 656.25).
    let (ls_scale, ls_x, ls_y) = fit_canvas((1920.0, 1080.0), (1080.0, 1920.0));
    assert!((ls_scale - 0.5625).abs() < 1e-6);
    assert!(ls_x.abs() < 1e-6);
    assert!((ls_y - 656.25).abs() < 1e-6);

    // Tall portrait 1000x3000 in 1080x1920 -> scale 0.64, offset (220.0, 0.0).
    let (tp_scale, tp_x, tp_y) = fit_canvas((1000.0, 3000.0), (1080.0, 1920.0));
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
        assert_eq!(fit_canvas((pw, ph), (cw, ch)), (1.0, 0.0, 0.0));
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
fn clean_imported_layer_name_passes_bare_layer_names_through_unchanged() {
    // DF-001b: bare names must survive clean_imported_layer_name
    // byte-for-byte so three_d_layers entries keep matching the drive-loop keys.
    use psd_compositor::utility_effectcraft_runner::clean_imported_layer_name;

    assert_eq!(clean_imported_layer_name("Layer 3"), "Layer 3");
    assert_eq!(clean_imported_layer_name("Layer 1"), "Layer 1");
    assert_eq!(clean_imported_layer_name("Background"), "Background");
    assert_eq!(clean_imported_layer_name("BG / Sky"), "BG / Sky");
    // Only a trailing `.psd`/`.psb` filename component is stripped.
    assert_eq!(clean_imported_layer_name("Layer 3/fixture.psd"), "Layer 3");
}

#[test]
fn session_drive_layer_mapping_resolves_every_three_d_layer_name() {
    // DF-001b regression guard: every name in a synthetic three_d_layers
    // list must resolve in the drive-loop mapping.
    use psd_compositor::capabilities_compositor_session_drive::build_session_drive_layer_mapping;
    use psd_compositor::utility_effectcraft_runner::clean_imported_layer_name;
    use psd_compositor::utility_effectcraft_runner::layer_manifest_key;

    let raw_names = ["Layer 1/fixture-simple.psd", "Layer 2", "Layer 3"];
    let layer_ids = [11u32, 12, 13];
    let manifest_layers = vec![
        manifest_layer("layer_1", "Layer 1"),
        manifest_layer("layer_2", "Layer 2"),
        manifest_layer("layer_3", "Layer 3"),
        manifest_layer("unmapped", "Unmapped"),
    ];
    // Exercise the raw + cleaned + manifest-key binding paths only.
    let mapping = build_session_drive_layer_mapping(&raw_names, &layer_ids, &manifest_layers);

    let three_d_layers: Vec<String> = vec![
        clean_imported_layer_name(raw_names[0]),
        "Layer 2".to_owned(),
        "Layer 3".to_owned(),
        layer_manifest_key(raw_names[0]).unwrap_or_default(),
        layer_manifest_key(raw_names[1]).unwrap_or_default(),
        layer_manifest_key(raw_names[2]).unwrap_or_default(),
        "layer_3".to_owned(),
    ];
    for name in &three_d_layers {
        let id = mapping.get(name).copied();
        assert!(
            id.is_some(),
            "three_d_layers entry '{name}' must resolve to a layer id in the session-drive mapping"
        );
        let expected = match name.as_str() {
            "Layer 1" | "layer_1" => 11,
            "Layer 2" | "layer_2" => 12,
            "Layer 3" | "layer_3" => 13,
            _ => panic!("unexpected three_d_layers name: {name}"),
        };
        assert_eq!(id, Some(expected), "resolved id for '{name}'");
    }

    // Split-brain pin: the cleaned form and the manifest-key form of the
    // same layer must land on one id, otherwise the guard would resolve
    // the same layer to two different ids.
    let manifest_key_0 =
        layer_manifest_key(raw_names[0]).expect("Layer 1 must be manifest-keyable");
    assert_eq!(
        mapping.get("Layer 1"),
        mapping.get(&manifest_key_0),
        "cleaned name and manifest key of the same layer must resolve to the same id"
    );

    // Unmapped manifest IDs must stay absent.
    assert!(!mapping.contains_key("unmapped"));

    // A name not in the manifest and not an imported layer stays absent
    // from the mapping; the drive loop's `three_d_layers` guard would list
    // it in `missing_three_d` and fire the DF-001b warn.
    assert!(!mapping.contains_key("Layer 9"));
}

#[test]
fn session_drive_layer_mapping_prefers_psd_ids_over_numbers_in_layer_names() {
    use psd_compositor::capabilities_compositor_session_drive::build_session_drive_layer_mapping;
    use psd_compositor::utility_effectcraft_runner::layer_manifest_key;

    let manifest = [
        manifest_layer("layer_1", "grunge copy 3"),
        manifest_layer("layer_3", "Pally right"),
        manifest_layer("layer_42", "Layer 3"),
    ];
    let raw_names = [
        "grunge copy 3/fixture-complex.psd",
        "Pally right/fixture-complex.psd",
        "Layer 3/fixture-complex.psd",
    ];
    assert!(layer_manifest_key(raw_names[0]).is_none());
    let layer_ids = [11, 13, 42];

    let mapping = build_session_drive_layer_mapping(&raw_names, &layer_ids, &manifest);
    assert_eq!(mapping.get("layer_1"), Some(&11));
    assert_eq!(mapping.get("layer_3"), Some(&13));
    assert_eq!(mapping.get("layer_42"), Some(&42));
    assert_eq!(mapping.get("Layer 3"), Some(&42));
}

/// SA-S2-001: duplicate display names bind one-to-one by occurrence — the
/// k-th same-named imported layer maps to the k-th same-named manifest entry.
#[test]
fn session_drive_layer_mapping_disambiguates_duplicate_names_by_occurrence() {
    use psd_compositor::capabilities_compositor_session_drive::build_session_drive_layer_mapping;

    let manifest = [
        manifest_layer("ink-1", "Ink"),
        manifest_layer("ink-2", "Ink"),
    ];
    let raw_names = ["Ink/fixture.psd", "Ink/fixture.psd"];
    let layer_ids = [21u32, 22];

    let mapping = build_session_drive_layer_mapping(&raw_names, &layer_ids, &manifest);
    assert_eq!(
        mapping.get("ink-1"),
        Some(&21),
        "first duplicate binds first entry"
    );
    assert_eq!(
        mapping.get("ink-2"),
        Some(&22),
        "second duplicate binds second entry"
    );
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
    assert_eq!(comp.get("frameRate").and_then(|v| v.as_f64()), Some(30.0));
    let fractional = session_comp_new_params("NTSC", 29.97, 10.0);
    assert_eq!(fractional["frameRate"].as_f64(), Some(29.97));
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

#[test]
fn persistent_fake_transport_prepare_scene_applies_mask_reveal_for_brush_layers() {
    use psd_animator::build_animator_orchestrator;
    use psd_compositor::CompositorRequestVO;
    use psd_compositor::root_compositor_container::CompositorContainer;
    use psd_scripting::{
        CapabilitiesLayerClassifier, CapabilitiesManifestWriter, CapabilitiesPsdAdapter,
        CapabilitiesTimelineCalculator, build_scripting_orchestrator,
    };
    use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;

    let scripting = std::sync::Arc::new(build_scripting_orchestrator(
        std::sync::Arc::new(CapabilitiesPsdAdapter::new()),
        std::sync::Arc::new(CapabilitiesLayerClassifier::new()),
        std::sync::Arc::new(CapabilitiesTimelineCalculator::new()),
        std::sync::Arc::new(CapabilitiesManifestWriter::new()),
    ));
    let animator = std::sync::Arc::new(build_animator_orchestrator(None, None, None, None));
    let container = CompositorContainer::new()
        .with_fake_transport()
        .with_aggregates(scripting, animator);
    let orch = container.orchestrator().expect("orchestrator wired");

    let fixture = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fixture-simple.psd");
    let dir = tempfile::tempdir().expect("tempdir");
    let req = CompositorRequestVO::prepare_scene(fixture, dir.path().to_path_buf())
        .with_effectcraft_transport(EffectcraftTransportConfig::Fake);

    let resp = orch.execute(req).expect("prepare_scene over Fake");
    let scene = resp.scene.expect("scene in response");
    assert!(
        scene.ecproj_path.is_file(),
        "Fake persistent path must save .ecproj"
    );
    let saved_raw = std::fs::read_to_string(&scene.ecproj_path).expect("read saved ecproj");
    let saved: serde_json::Value = serde_json::from_str(&saved_raw).expect("parse saved ecproj");
    let shapes = saved["shapes"].as_array().expect("shapes recorded");
    assert!(
        !shapes.is_empty(),
        "Fake persistent path must record mask-reveal shape layers"
    );
    for shape in shapes {
        assert!(
            shape["name"]
                .as_str()
                .is_some_and(|n| n.starts_with("BrushReveal_")),
            "every recorded shape must be a mask-reveal capsule: {:?}",
            shape
        );
        // Non-zero cross-axis on the recorded static size.
        let size = shape["size"].as_array().expect("shape size recorded");
        let (w, h) = (
            size[0].as_f64().unwrap_or(0.0),
            size[1].as_f64().unwrap_or(0.0),
        );
        assert!(
            w > 0.0 || h > 0.0,
            "size {size:?} must have a positive axis"
        );
    }
    let mattes = saved["track_mattes"]
        .as_array()
        .expect("track_mattes recorded");
    assert!(
        !mattes.is_empty(),
        "Fake persistent path must record alpha track mattes"
    );
    assert!(
        mattes.iter().all(|m| m["kind"] == "alpha"),
        "every track matte must be an alpha matte"
    );
    let kfs = saved["keyframes"].as_array().expect("keyframes recorded");
    assert!(
        !kfs.is_empty(),
        "Fake persistent path must record brush keyframes"
    );
    // The reveal emits animated rectangle geometry.
    let mask_reveal_paths = [
        "contents/group/contents/rect/roundness",
        "contents/group/contents/rect/size",
        "transform/position",
    ];
    for path in mask_reveal_paths {
        let entries = kfs.iter().filter(|k| k["path"] == path).collect::<Vec<_>>();
        assert!(!entries.is_empty(), "no keyframes recorded for {path}");
    }
    // Wired pipeline camera check: the fake session state must carry the
    // `Camera Null` layer (id 1) and the null's position keyframes.
    let cameras = saved["cameras"].as_array().expect("cameras recorded");
    assert_eq!(
        cameras.len(),
        1,
        "the fixture's animator emits camera keyframes, so exactly one camera layer must exist"
    );
    assert_eq!(cameras[0]["id"], 1);
    assert_eq!(cameras[0]["name"], "Main Camera");
    let nulls = saved["nulls"].as_array().expect("nulls recorded");
    assert_eq!(
        nulls.len(),
        1,
        "the camera capability must create exactly one null object"
    );
    assert_eq!(nulls[0]["id"], 1);
    assert_eq!(nulls[0]["name"], "Camera Null");
    let null_kfs: Vec<_> = kfs.iter().filter(|k| k["layer"] == 1).collect();
    assert!(
        !null_kfs.is_empty(),
        "null layer must carry position keyframes"
    );
    let null_paths: Vec<&str> = null_kfs
        .iter()
        .map(|k| k["path"].as_str().expect("path str"))
        .collect();
    assert!(
        null_paths.contains(&"transform/position"),
        "null keyframe missing transform/position: {null_paths:?}"
    );
    // The camera layer itself must not carry any keyframes anymore.
    let cam_kfs: Vec<_> = kfs
        .iter()
        .filter(|k| k["layer"] == 1 && k["path"] != "transform/position")
        .collect();
    assert!(
        cam_kfs.is_empty(),
        "camera layer must not carry orientation/poi/zoom keyframes: {cam_kfs:?}"
    );
    // Gaussian blur: one `effect.apply` call per shape layer, each targeting
    // `ec.blur.gaussian`, plus one `prop.set` per shape for blurriness.
    let effect_calls = saved["effect_calls"]
        .as_array()
        .expect("effect_calls recorded");
    assert!(
        !effect_calls.is_empty(),
        "Fake persistent path must record effect.apply calls for blur setup"
    );
    for call in effect_calls {
        assert_eq!(
            call["effect"], "ec.blur.gaussian",
            "every effect.apply call must target ec.blur.gaussian: {call:?}"
        );
    }
    let prop_sets = saved["prop_sets"].as_array().expect("prop_sets recorded");
    let blur_prop_sets: Vec<_> = prop_sets
        .iter()
        .filter(|ps| {
            ps["path"]
                .as_str()
                .is_some_and(|path| path.ends_with("/blurriness"))
        })
        .collect();
    assert_eq!(
        blur_prop_sets.len(),
        effect_calls.len(),
        "one blurriness prop.set per effect.apply call"
    );
    for ps in &blur_prop_sets {
        assert_eq!(ps["value"], 40.0, "blurriness value must be 40: {ps:?}");
    }
}

#[test]
fn bind_manifest_layer_by_name_matches_layer_or_raw_name_and_preserves_existing() {
    use psd_compositor::utility_effectcraft_runner::bind_manifest_layer_by_name;

    let manifest_layers = vec![
        manifest_layer("bg", "Background"),
        manifest_layer("ink", "Ink_01"),
        manifest_layer("", "EmptyId"),
        manifest_layer("unmatched", "Other"),
    ];
    let mut mapping = HashMap::new();
    mapping.insert("ink".to_owned(), 99);

    // Matches `layer_name` ("Background") for a non-numbered layer.
    bind_manifest_layer_by_name(
        &mut mapping,
        &manifest_layers,
        "01 Background",
        "Background",
        1,
        0,
    );
    assert_eq!(mapping.get("bg"), Some(&1));

    // Matches `raw_name` ("Ink_01"), but must NOT overwrite existing mapping for "ink".
    bind_manifest_layer_by_name(&mut mapping, &manifest_layers, "Ink_01", "Ink", 2, 0);
    assert_eq!(mapping.get("ink"), Some(&99));

    // Empty `id` is ignored even when name matches.
    bind_manifest_layer_by_name(&mut mapping, &manifest_layers, "EmptyId", "EmptyId", 3, 0);
    assert!(!mapping.contains_key(""));
    assert!(!mapping.contains_key("unmatched"));
    assert_eq!(mapping.len(), 2);
}

#[test]
fn duplicate_names_bind_to_distinct_manifest_layers() {
    use psd_compositor::utility_effectcraft_runner::bind_manifest_layer_by_name;

    let layers = vec![
        manifest_layer("first", "vm"),
        manifest_layer("second", "vm"),
    ];
    let mut mapping = HashMap::new();
    bind_manifest_layer_by_name(&mut mapping, &layers, "vm 2", "vm 2", 10, 0);
    bind_manifest_layer_by_name(&mut mapping, &layers, "vm", "vm", 20, 1);
    assert_eq!(mapping.get("first"), Some(&10));
    assert_eq!(mapping.get("second"), Some(&20));
}

#[test]
fn all_layer_set_switch_call_sites_send_plural_layers_param() {
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use psd_compositor::utility_effectcraft_motion_blur::MOTION_BLUR_SWITCHES;
    use psd_compositor::utility_effectcraft_motion_blur::disable_motion_blur_switches;
    use psd_compositor::utility_effectcraft_motion_blur::disable_motion_blur_switches_cli;
    use psd_compositor::utility_effectcraft_three_d_camera::THREE_D_CAMERA_SWITCHES;
    use psd_compositor::utility_effectcraft_three_d_camera::enable_three_d_camera_switches;
    use psd_compositor::utility_effectcraft_three_d_camera::enable_three_d_camera_switches_cli;
    use serde_json::{Value, json};

    fn assert_plural_layers(params: &Value, ctx: &str) {
        let layers = params
            .get("layers")
            .and_then(Value::as_array)
            .unwrap_or_else(|| {
                panic!("{ctx}: params[\"layers\"] missing or not an array: {params}")
            });
        assert!(
            !layers.is_empty(),
            "{ctx}: params[\"layers\"] must be a non-empty array, got {layers:?}"
        );
        assert!(
            !params.get("layer").is_some(),
            "{ctx}: legacy singular `layer` param must not be sent alongside `layers`: {params}"
        );
    }

    // Session-executor path: record every `layer.setSwitch` params value
    // emitted by the production call sites.
    let mut three_d_sent: Vec<Value> = Vec::new();
    let three_d_recorder = |cmd: &str, params: Value| -> Result<Value, CompositorDomainError> {
        if cmd == "layer.setSwitch" {
            three_d_sent.push(params);
        }
        Ok(json!({ "ok": true }))
    };
    let mut mb_sent: Vec<Value> = Vec::new();
    let mb_recorder = |cmd: &str, params: Value| -> Result<Value, CompositorDomainError> {
        if cmd == "layer.setSwitch" {
            mb_sent.push(params);
        }
        Ok(json!({ "ok": true }))
    };

    enable_three_d_camera_switches(5, three_d_recorder).expect("threeD session switches");
    disable_motion_blur_switches(5, mb_recorder).expect("motionBlur session switches");

    let sent: Vec<Value> = [three_d_sent, mb_sent].into_iter().flatten().collect();

    assert_eq!(
        sent.len(),
        THREE_D_CAMERA_SWITCHES.len() + MOTION_BLUR_SWITCHES.len(),
        "one setSwitch per switch-const entry (exactly the threeD + motionBlur kinds)"
    );
    for params in &sent {
        assert_plural_layers(params, "session setSwitch");
        assert_eq!(
            params
                .get("layers")
                .and_then(Value::as_array)
                .unwrap_or_else(|| {
                    panic!(
                        "session setSwitch: params[\"layers\"] missing or not an array: {params}"
                    )
                }),
            &[json!(5)],
            "session setSwitch must carry the numeric layer id: {params}"
        );
        assert_eq!(
            params.get("value"),
            Some(&json!(params["switch"] == "threeD")),
            "threeD must be enabled and motionBlur disabled: {params}"
        );
        let switch_kind = params.get("switch").and_then(Value::as_str);
        assert!(
            (THREE_D_CAMERA_SWITCHES
                .iter()
                .any(|&s| Some(s) == switch_kind)
                || MOTION_BLUR_SWITCHES.iter().any(|&s| Some(s) == switch_kind)),
            "unexpected switch kind (expected threeD or motionBlur): {params}"
        );
    }

    // CLI `run_cmd` path: record the `--params` JSON strings. The CLI
    // helpers take `run_cmd: &mut F` (a sized `F`), so the recorder is a
    // sized closure owned directly (no `dyn` box).
    let mut cli_sent: Vec<Value> = Vec::new();
    let mut cli_recorder = |_path: &std::path::Path,
                            args: &[&str]|
     -> Result<Value, CompositorDomainError> {
        assert_eq!(
            args.first(),
            Some(&"exec"),
            "CLI runner arg layout: args[0]"
        );
        let cmd = args.get(1).copied().unwrap_or_default();
        if cmd == "layer.setSwitch" {
            // Find `--params` explicitly so a positional layout shift is
            // caught instead of silently reading the wrong string.
            let params_idx = args
                .iter()
                .position(|&a| a == "--params")
                .unwrap_or_else(|| panic!("CLI setSwitch call is missing --params flag: {args:?}"));
            let params_str = args
                .get(params_idx + 1)
                .copied()
                .unwrap_or_else(|| panic!("CLI setSwitch --params flag has no value: {args:?}"));
            let params: Value = serde_json::from_str(params_str).unwrap_or_else(|e| {
                panic!("CLI setSwitch --params is not valid JSON: {params_str}: {e}")
            });
            cli_sent.push(params);
        }
        Ok(json!({ "ok": true }))
    };

    enable_three_d_camera_switches_cli(
        std::path::Path::new("/tmp/whatever.ecproj"),
        7,
        &mut cli_recorder,
    )
    .expect("threeD CLI switches");
    disable_motion_blur_switches_cli(
        std::path::Path::new("/tmp/whatever.ecproj"),
        7,
        &mut cli_recorder,
    )
    .expect("motionBlur CLI switches");

    assert_eq!(
        cli_sent.len(),
        THREE_D_CAMERA_SWITCHES.len() + MOTION_BLUR_SWITCHES.len(),
        "CLI path emits one setSwitch per switch-const entry (exactly the threeD + motionBlur kinds)"
    );
    for params in &cli_sent {
        assert_plural_layers(params, "CLI setSwitch");
        assert_eq!(
            params
                .get("layers")
                .and_then(Value::as_array)
                .expect("layers array (already asserted non-empty by assert_plural_layers)"),
            &[json!(7)],
            "CLI layers array must carry the numeric layer id: {params}"
        );
    }
}

#[test]
fn layer_target_and_payload_builders_preserve_numeric_names_and_escape_special_chars() {
    use psd_compositor::taxonomy_compositor_vo::LayerTarget;
    use psd_compositor::utility_effectcraft_params::{
        keyframe_scalar_params, keyframe_vec3_params,
    };
    use psd_compositor::utility_effectcraft_runner::{
        session_comp_new_params, session_timing_params,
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
