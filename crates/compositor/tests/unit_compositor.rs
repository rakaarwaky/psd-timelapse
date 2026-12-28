//! Unit tests for `psd-compositor` capabilities, taxonomy, and utilities.

use std::collections::HashMap;
use std::path::Path;

#[test]
fn psd_fit_transform_scales_and_centers_1500x1500_in_1080x1920() {
    use psd_compositor::utility_fit_transform::compute_psd_fit_transform;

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
    use serde_json::json;

    let raw_names = ["Layer 1/fixture-simple.psd", "Layer 2", "Layer 3"];
    let layer_ids = [11u32, 12, 13];
    let manifest_layers: Vec<serde_json::Value> = vec![
        json!({ "id": "layer_1", "name": "Layer 1" }),
        json!({ "id": "layer_2", "name": "Layer 2" }),
        json!({ "id": "layer_3", "name": "Layer 3" }),
        json!({ "id": "unmapped", "name": "Unmapped" }),
    ];
    // Exercise the raw + cleaned + manifest-key binding paths only.
    let mapping =
        build_session_drive_layer_mapping(&raw_names, &layer_ids, &manifest_layers, false);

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

    // With the Fake fallback disabled the unmapped manifest id stays
    // absent — the drive loop's fake-transport path is what binds it.
    assert!(!mapping.contains_key("unmapped"));

    // A name not in the manifest and not an imported layer stays absent
    // from the mapping; the drive loop's `three_d_layers` guard would list
    // it in `missing_three_d` and fire the DF-001b warn.
    assert!(!mapping.contains_key("Layer 9"));

    // bind_fake_fallback: true pins the fake-transport path — the unmapped
    // manifest id gets bound to an existing layer id by
    // bind_fake_manifest_layer_fallback.
    let mapping_fallback =
        build_session_drive_layer_mapping(&raw_names, &layer_ids, &manifest_layers, true);
    assert!(
        matches!(
            mapping_fallback.get("unmapped"),
            Some(11) | Some(12) | Some(13)
        ),
        "fake fallback must bind the unmapped manifest id to an existing layer id"
    );
}

#[test]
fn session_drive_layer_mapping_prefers_psd_ids_over_numbers_in_layer_names() {
    use psd_compositor::capabilities_compositor_session_drive::build_session_drive_layer_mapping;
    use psd_compositor::utility_effectcraft_runner::layer_manifest_key;
    use serde_json::json;

    let manifest = [
        json!({"id": "layer_1", "name": "grunge copy 3"}),
        json!({"id": "layer_3", "name": "Pally right"}),
        json!({"id": "layer_42", "name": "Layer 3"}),
    ];
    let raw_names = [
        "grunge copy 3/fixture-complex.psd",
        "Pally right/fixture-complex.psd",
        "Layer 3/fixture-complex.psd",
    ];
    assert!(layer_manifest_key(raw_names[0]).is_none());
    let layer_ids = [11, 13, 42];

    let mapping = build_session_drive_layer_mapping(&raw_names, &layer_ids, &manifest, false);
    assert_eq!(mapping.get("layer_1"), Some(&11));
    assert_eq!(mapping.get("layer_3"), Some(&13));
    assert_eq!(mapping.get("layer_42"), Some(&42));
    assert_eq!(mapping.get("Layer 3"), Some(&42));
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

struct RecordingSession {
    calls: Vec<(String, serde_json::Value)>,
    brush_layer_id: String,
    import_brush_calls: usize,
    camera_id: Option<u64>,
    fail_command: Option<&'static str>,
}

impl RecordingSession {
    fn with_brush_layer_id(id: &str) -> Self {
        Self {
            calls: Vec::new(),
            brush_layer_id: id.to_owned(),
            import_brush_calls: 0,
            camera_id: None,
            fail_command: None,
        }
    }

    fn with_camera_id(camera_id: u64) -> Self {
        Self {
            camera_id: Some(camera_id),
            fail_command: None,
            calls: Vec::new(),
            brush_layer_id: String::new(),
            import_brush_calls: 0,
        }
    }

    fn without_camera_id() -> Self {
        Self {
            camera_id: None,
            fail_command: None,
            calls: Vec::new(),
            brush_layer_id: String::new(),
            import_brush_calls: 0,
        }
    }

    fn failing_on(camera_id: u64, command: &'static str) -> Self {
        Self {
            camera_id: Some(camera_id),
            fail_command: Some(command),
            calls: Vec::new(),
            brush_layer_id: String::new(),
            import_brush_calls: 0,
        }
    }
}

impl psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol
    for RecordingSession
{
    fn connect(
        &mut self,
        _: psd_shared::EffectcraftTransportConfig,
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
        if command == "layer.newCamera" || command == "layer.newNull" {
            return Ok(match self.camera_id {
                Some(id) if command == "layer.newNull" => {
                    serde_json::json!({"result": {"id": id + 1}})
                }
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
        self.import_brush_calls += 1;
        let id = if self.brush_layer_id.is_empty() {
            "1".to_owned()
        } else {
            self.brush_layer_id.clone()
        };
        Ok(psd_compositor::taxonomy_compositor_vo::LayerId::new(id))
    }

    fn import_cursor_overlay(
        &mut self,
    ) -> Result<
        psd_compositor::taxonomy_compositor_vo::LayerId,
        psd_compositor::taxonomy_compositor_error::CompositorDomainError,
    > {
        Ok(psd_compositor::taxonomy_compositor_vo::LayerId::new(
            "2".to_owned(),
        ))
    }
}

#[test]
fn camera_capability_applies_null_position_only() {
    use psd_compositor::capabilities_compositor_camera::CapabilitiesCompositorEffectcraftCamera;
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftCameraProtocol;
    use serde_json::{Value, json};

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("camera-manifest.json");
    std::fs::write(
        &manifest_path,
        serde_json::to_string(&json!({
            "camera_keyframes": [
                {
                    "frame": 0,
                    "position": {"x": 10.0, "y": -20.0, "z": -500.0}
                },
                {
                    "frame": 30,
                    "position": {"x": 0.0, "y": 0.0, "z": -500.0}
                },
                {
                    "frame": 60
                },
                {
                    "frame": 90,
                    "position": {"x": 5.0, "y": 5.0, "z": 0.0}
                }
            ]
        }))
        .unwrap(),
    )
    .unwrap();

    let mut session = RecordingSession::with_camera_id(7);
    let applied = CapabilitiesCompositorEffectcraftCamera::new()
        .apply_camera_keyframes_from_manifest_session(&mut session, &manifest_path, 30.0)
        .expect("camera manifest");
    // Only entries carrying a `position` produce a keyframe: 3 of 4.
    assert_eq!(applied, 3);

    // The capability creates a 3D null, creates the camera, and links
    // the camera to the null via layer.setParent.
    let commands: Vec<&str> = session.calls.iter().map(|(c, _)| c.as_str()).collect();
    assert!(
        commands.contains(&"layer.newNull"),
        "commands: {commands:?}"
    );
    assert!(
        commands.contains(&"layer.newCamera"),
        "commands: {commands:?}"
    );
    assert!(
        commands.contains(&"layer.setParent"),
        "commands: {commands:?}"
    );
    let null_call = session
        .calls
        .iter()
        .find(|(c, _)| c == "layer.newNull")
        .expect("layer.newNull call");
    assert_eq!(
        null_call.1.get("name"),
        Some(&json!("Camera Null")),
        "null name param"
    );
    let link_call = session
        .calls
        .iter()
        .find(|(c, _)| c == "layer.setParent")
        .expect("layer.setParent call");
    assert_eq!(
        link_call.1.get("layers"),
        Some(&json!([7])),
        "link layers must be the camera id (7)"
    );
    assert_eq!(
        link_call.1.get("parent"),
        Some(&json!(8)),
        "link parent must be the null id (8)"
    );

    let timing = session
        .calls
        .iter()
        .find(|(cmd, _)| cmd == "layer.timing")
        .expect("camera preroll");
    assert_eq!(timing.1, json!({"layers": [7], "in": -1.0 / 30.0}));
    assert!(session.calls.iter().any(|(cmd, params)| {
        cmd == "prop.set"
            && *params == json!({"layer": 7, "path": "cameraOptions/zoom", "value": 3000.0})
    }));

    // Position keyframes are applied to the null layer only.
    let find = |path: &str| {
        session
            .calls
            .iter()
            .filter(|(cmd, p)| {
                cmd == "prop.addKey" && p.get("path").and_then(Value::as_str) == Some(path)
            })
            .collect::<Vec<_>>()
    };

    let pos_calls = find("transform/position");
    assert_eq!(pos_calls.len(), 3);
    assert_eq!(pos_calls[0].1.get("layer"), Some(&json!(8)));
    assert_eq!(pos_calls[0].1.get("time"), Some(&json!(0.0)));
    assert_eq!(
        pos_calls[0].1.get("value"),
        Some(&json!([550.0, 940.0, -500.0]))
    );
    // Frame 30: z=-500 passes through unchanged (no negation).
    assert_eq!(pos_calls[1].1.get("time"), Some(&json!(1.0)));
    assert_eq!(
        pos_calls[1].1.get("value"),
        Some(&json!([540.0, 960.0, -500.0]))
    );
    assert_eq!(pos_calls[2].1.get("time"), Some(&json!(3.0)));
    assert_eq!(
        pos_calls[2].1.get("value"),
        Some(&json!([545.0, 965.0, 0.0]))
    );

    // No orientation, poi, or zoom keyframes any more.
    assert!(find("transform/orientation").is_empty());
    assert!(find("transform/poi").is_empty());
    assert!(find("cameraOptions/zoom").is_empty());

    // The null and the camera are switched to threeD via the shared
    // `utility_effectcraft_three_d_camera` switch-on logic.
    let three_d_calls: Vec<_> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "layer.setSwitch" && p.get("switch").and_then(Value::as_str) == Some("threeD")
        })
        .collect();
    assert_eq!(
        three_d_calls.len(),
        2,
        "null and camera must be threeD: {three_d_calls:?}"
    );
    assert_eq!(three_d_calls[0].1.get("layers"), Some(&json!([8])));
    assert_eq!(three_d_calls[1].1.get("layers"), Some(&json!([7])));
    for call in &three_d_calls {
        assert_eq!(call.1.get("value"), Some(&json!(true)));
    }
}

#[test]
fn parse_brush_manifest_defaults_omitted_opacity_size_opacity() {
    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("brush-manifest.json");
    std::fs::write(
        &manifest_path,
        serde_json::json!({
            "brush_layers": {
                "Layer 1": {
                    "name": "layer_1",
                    "animation_type": "drag",
                    "layer_id": "layer_1",
                    "keyframes": [
                        { "frame": 12, "opacity": 1.0, "scale": 0.0,
                          "position": { "x": 100.0, "y": 200.0, "z": 0.0 } }
                    ]
                }
            }
        })
        .to_string(),
    )
    .expect("write manifest");

    let layers = psd_compositor::EffectcraftKeyframes::parse_brush_manifest(&manifest_path)
        .expect("parse brush manifest");
    assert_eq!(layers.len(), 1);
    assert_eq!(layers[0].layer_id, "layer_1");
    assert_eq!(layers[0].motion_keyframes.len(), 1);
    assert!((layers[0].motion_keyframes[0].opacity - 1.0).abs() < 1e-9);
    assert_eq!(layers[0].brush_keyframes.len(), 0);
}

#[test]
fn parse_brush_manifest_defaults_omitted_motion_opacity_without_dropping_layer() {
    use psd_compositor::capabilities_compositor_brush_keyframe::CapabilitiesCompositorEffectcraftBrushKeyframe;

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("brush-manifest.json");
    std::fs::write(
        &manifest_path,
        serde_json::json!({
            "brush_layers": {
                "Layer 1": {
                    "name": "layer_1",
                    "animation_type": "drag",
                    "layer_id": "layer_1",
                    "keyframes": [
                        { "frame": 12, "opacity": 1.0, "scale": 0.0,
                          "position": { "x": 100.0, "y": 200.0, "z": 0.0 } }
                    ]
                }
            }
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
    use psd_compositor::EffectcraftKeyframes;

    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[]),
        Vec::<i64>::new()
    );
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(10, 20)]),
        vec![0, 9, 21]
    );
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(0, 15)]),
        vec![16]
    );
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(1, 15)]),
        vec![0, 16]
    );
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(0, 0)]),
        vec![1]
    );
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(1, 1)]),
        vec![0, 2]
    );
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(10, 10)]),
        vec![0, 9, 11]
    );
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(10, 20), (21, 30)]),
        vec![0, 9, 31]
    );
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(10, 20), (22, 30)]),
        vec![0, 9, 21, 31]
    );
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(10, 20), (25, 30)]),
        vec![0, 9, 21, 24, 31]
    );
    // Unsorted, overlapping/nested, and reversed bounds
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(30, 25), (12, 18), (20, 10)]),
        vec![0, 9, 21, 24, 31]
    );
    // Negative-frame windows are clamped/skipped without emitting negative indices
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(-5, -2)]),
        Vec::<i64>::new()
    );
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(-5, -2), (10, 20)]),
        vec![0, 9, 21]
    );
    assert_eq!(
        EffectcraftKeyframes::brush_hide_opacity_frames(&[(-5, 3)]),
        vec![4]
    );
}

#[test]
fn brush_hidden_outside_stroke_windows() {
    use psd_compositor::taxonomy_compositor_vo::{
        BrushKeyframeOp, BrushLayerManifest, MotionKeyframeVO,
    };
    use psd_compositor::utility_effectcraft_runner::plan_brush_keyframes;

    // Stroke window [5, 15]: brush must be hidden (opacity 0) outside it,
    // i.e. at frames 0 and 16 (and the pre-window frame 4).
    let layers = vec![BrushLayerManifest {
        brush_stroke: None,
        layer_id: "brush_layer".to_string(),
        motion_keyframes: vec![
            MotionKeyframeVO::new(5, 100.0, 200.0, 1.0),
            MotionKeyframeVO::new(15, 150.0, 250.0, 1.0),
        ],
        brush_keyframes: vec![],
    }];

    let cross_axes: std::collections::HashMap<String, f64> =
        std::collections::HashMap::from([("brush_layer".to_string(), 200.0)]);

    let ops = plan_brush_keyframes(&layers, 30.0, (0.72, 0.0, 420.0), &cross_axes);

    let find_opacity = |t: f64| -> bool {
        ops.iter().any(|op| matches!(op, BrushKeyframeOp::Scalar {
            path, time_sec, value } if *path == "transform/opacity" && (*time_sec - t).abs() < 1e-9 && *value == 0.0))
    };

    assert!(find_opacity(0.0), "opacity should be 0 at frame 0");
    assert!(find_opacity(4.0 / 30.0), "opacity should be 0 at frame 4");
    assert!(find_opacity(16.0 / 30.0), "opacity should be 0 at frame 16");
}

#[test]
fn parse_brush_manifest_value_handles_null_non_default_empty_and_missing_fields() {
    use psd_animator::BrushManifestVO;
    use psd_compositor::EffectcraftKeyframes;
    use serde_json::json;

    // Missing `brush_layers` defaults to an empty map (serde default).
    let empty: BrushManifestVO = serde_json::from_value(json!({})).expect("empty brush manifest");
    let parsed_empty = EffectcraftKeyframes::parse_brush_manifest_value(&empty)
        .expect("parse empty brush manifest");
    assert!(parsed_empty.is_empty());

    // Non-array `brush_layers` fails typed deserialization.
    assert!(serde_json::from_value::<BrushManifestVO>(json!({"brush_layers": "bad"})).is_err());

    // Valid typed manifest: one layer with two keyframes, one layer without.
    let value: BrushManifestVO = serde_json::from_value(json!({
        "brush_layers": {
            "layer_1": {
                "name": "layer_1",
                "animation_type": "drag",
                "layer_id": "layer_1",
                "animation_type": "brush",
                "keyframes": [
                    { "frame": 5, "opacity": 0.4, "scale": 0.0, "position": { "x": 10.0, "y": 20.0, "z": 0.0 } },
                    { "frame": 6, "opacity": 1.0, "scale": 0.0, "position": { "x": 12.0, "y": 22.0, "z": 0.0 } }
                ]
            },
            "layer_2": {
                "name": "layer_2",
                "animation_type": "drag",
                "layer_id": "layer_2",
                "animation_type": "drag",
                "keyframes": []
            }
        }
    }))
    .expect("valid brush manifest");

    let parsed = EffectcraftKeyframes::parse_brush_manifest_value(&value)
        .expect("parse valid brush manifest");
    assert_eq!(parsed.len(), 2);
    assert_eq!(parsed[0].motion_keyframes.len(), 2);
    assert!((parsed[0].motion_keyframes[0].opacity - 0.4).abs() < 1e-9);
    assert!((parsed[0].motion_keyframes[1].opacity - 1.0).abs() < 1e-9);
    assert!(parsed[1].motion_keyframes.is_empty());
    assert!(parsed[1].brush_keyframes.is_empty());
}

#[test]
fn session_apply_brush_manifest_keys_scale_and_opacity_when_brush_keyframes_absent() {
    use psd_compositor::taxonomy_compositor_vo::{BrushLayerManifest, MotionKeyframeVO};
    use psd_compositor::utility_effectcraft_runner::session_apply_brush_manifest;
    use serde_json::{Value, json};

    let layers = vec![BrushLayerManifest {
        brush_stroke: Some(psd_shared::taxonomy_common_vo::BrushStrokeVO {
            axis: psd_shared::taxonomy_common_vo::SweepAxis::Horizontal,
            diameter_psd: 240.0,
        }),
        layer_id: "layer_1".to_string(),
        motion_keyframes: vec![
            MotionKeyframeVO::new(10, 100.0, 200.0, 0.8),
            MotionKeyframeVO::new(11, 150.0, 250.0, 1.0),
        ],
        brush_keyframes: vec![],
    }];

    let mut session = RecordingSession::with_brush_layer_id("42");
    session_apply_brush_manifest(
        &mut session,
        &layers,
        30.0,
        (0.72, 0.0, 420.0),
        &std::collections::HashMap::from([("layer_1".to_owned(), 500.0)]),
        &std::collections::HashMap::new(),
    )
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
    // Scale keyframes at first and last frame of each layer.
    assert_eq!(scale_calls.len(), 2);
    // The authored 240 PSD px diameter fits to 172.8 comp px even with conflicting legacy bounds.
    for sc in &scale_calls {
        let v = sc.get("value").unwrap();
        let arr = v.as_array().unwrap();
        assert!((arr[0].as_f64().unwrap() - 8.64).abs() < 1e-9);
        assert!((arr[1].as_f64().unwrap() - 8.64).abs() < 1e-9);
        assert_eq!(arr[2].as_f64(), Some(100.0));
    }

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
    assert!(session.calls.iter().any(|(cmd, params)| {
        cmd == "keys.interpolation"
            && *params
                == json!({"spatial": "linear", "keys": [
                    {"layer": 42, "path": "transform/position", "time": 10.0 / 30.0},
                    {"layer": 42, "path": "transform/position", "time": 11.0 / 30.0}
                ]})
    }));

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
    // From brush_hide_opacity_frames [0, 9, 12] + per-mk opacity: 10 (0.8*100), 11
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
    use psd_compositor::taxonomy_compositor_vo::{
        BrushKeyframeVO, BrushLayerManifest, MotionKeyframeVO,
    };
    use psd_compositor::utility_effectcraft_runner::session_apply_brush_manifest;
    use serde_json::{Value, json};

    // 1) Empty layers -> Ok(()) with no session calls
    let mut session = RecordingSession::with_brush_layer_id("42");
    session_apply_brush_manifest(
        &mut session,
        &[],
        30.0,
        (1.0, 0.0, 0.0),
        &std::collections::HashMap::new(),
        &std::collections::HashMap::new(),
    )
    .expect("empty layers is noop");
    assert_eq!(session.import_brush_calls, 0);
    assert!(session.calls.is_empty());

    // 2) Empty keyframe arrays -> must NOT import brush.png
    let mut session2 = RecordingSession::with_brush_layer_id("42");
    session_apply_brush_manifest(
        &mut session2,
        &[BrushLayerManifest {
            brush_stroke: None,
            layer_id: "l".to_string(),
            motion_keyframes: vec![],
            brush_keyframes: vec![],
        }],
        30.0,
        (1.0, 0.0, 0.0),
        &std::collections::HashMap::new(),
        &std::collections::HashMap::new(),
    )
    .expect("empty keyframe arrays ok");
    assert_eq!(session2.import_brush_calls, 0);
    assert!(session2.calls.is_empty());

    // 3) brush_keyframes present: bk.size no longer modulates scale; bk.opacity is emitted
    let bk_layers = vec![BrushLayerManifest {
        brush_stroke: None,
        layer_id: "layer_1".to_string(),
        motion_keyframes: vec![MotionKeyframeVO::new(10, 10.0, 20.0, 0.25)],
        brush_keyframes: vec![BrushKeyframeVO::new(10, 1.0, 50.0, 0.6)],
    }];
    let mut bk_session = RecordingSession::with_brush_layer_id("9");
    session_apply_brush_manifest(
        &mut bk_session,
        &bk_layers,
        30.0,
        (0.5, 10.0, 20.0),
        &std::collections::HashMap::new(),
        &std::collections::HashMap::new(),
    )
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
    // Scale keyframes at first AND last frame: both at t = 10/30.
    assert_eq!(bk_scales.len(), 2);
    assert!((bk_scales[0].0 - 10.0 / 30.0).abs() < 1e-9);
    // default cross = 200 * fit_scale(0.5) = 100; scale = 100 / 2000 * 100 = 5.0
    // bk.size is no longer used for scale.
    assert_eq!(bk_scales[0].1, json!([5.0, 5.0, 100.0]));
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
    // opacity hide + bk.opacity = 1 keyframe
    assert!(bk_opacities.iter().any(|(_, v)| (v - 60.0).abs() < 1e-9));

    // 4) Mixed layers: layer without brush_keyframes gets transform/scale at first/last frame
    let mixed_layers = vec![
        BrushLayerManifest {
            brush_stroke: None,
            layer_id: "a".to_string(),
            motion_keyframes: vec![MotionKeyframeVO::new(5, 1.0, 2.0, 0.5)],
            brush_keyframes: vec![],
        },
        BrushLayerManifest {
            brush_stroke: None,
            layer_id: "b".to_string(),
            motion_keyframes: vec![MotionKeyframeVO::new(20, 3.0, 4.0, 1.0)],
            brush_keyframes: vec![BrushKeyframeVO::new(20, 1.0, 40.0, 0.9)],
        },
    ];
    let mut mixed_session = RecordingSession::with_brush_layer_id("11");
    session_apply_brush_manifest(
        &mut mixed_session,
        &mixed_layers,
        30.0,
        (0.5, 0.0, 0.0),
        &std::collections::HashMap::new(),
        &std::collections::HashMap::new(),
    )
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
    assert_eq!(mixed_scales.len(), 3);
    // default cross = 200 * 0.5 = 100 -> scale = 100 / 2000 * 100 = 5.0
    assert_eq!(mixed_scales[0].1, json!([5.0, 5.0, 100.0]));
    assert_eq!(mixed_scales[1].1, json!([5.0, 5.0, 100.0]));
    assert_eq!(mixed_scales[2].1, json!([5.0, 5.0, 100.0]));

    // 5) non-numeric LayerId returns Validation error
    let mut bad_layer_session = RecordingSession::with_brush_layer_id("not-a-u32");
    assert!(
        session_apply_brush_manifest(
            &mut bad_layer_session,
            &bk_layers,
            30.0,
            (1.0, 0.0, 0.0),
            &std::collections::HashMap::new(),
            &std::collections::HashMap::new(),
        )
        .is_err()
    );
}

#[test]
fn mcp_stdio_brush_keyframe_runner_keys_scale_opacity_and_skips_empty() {
    use psd_compositor::capabilities_compositor_brush_keyframe::{
        BrushKeyframesConfig, CapabilitiesCompositorEffectcraftBrushKeyframe,
    };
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

        fn imported_comp_size(&self, _: &Path) -> Result<(f64, f64), CompositorDomainError> {
            // Simulate the imported PSD composition's real size (the fixture
            // PSD is 1500×1500, not the 1080×1920 target comp).
            Ok((1500.0, 1500.0))
        }
    }

    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj = dir.path().join("proj.ecproj");

    // 1) Empty brush_layers -> returns Ok(0) without importing brush.png or invoking runner
    let empty_manifest = dir.path().join("empty-brush.json");
    std::fs::write(&empty_manifest, r#"{"brush_layers": {}}"#).unwrap();
    let importer = MockImporter::default();
    let mut cmds: Vec<Vec<String>> = Vec::new();
    let layer_id = CapabilitiesCompositorEffectcraftBrushKeyframe::new()
        .apply_brush_keyframes_with_runner(
            &BrushKeyframesConfig {
                ecproj_path: &ecproj,
                importer: &importer,
                manifest_path: &empty_manifest,
                fps: 30.0,
                fit_transform: (0.72, 0.0, 420.0),
                cross_axes: &std::collections::HashMap::new(),
            },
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
            "brush_layers": {
                "layer_1": {
                    "name": "layer_1",
                    "animation_type": "drag",
                    "layer_id": "layer_1",
                    "keyframes": [
                        { "frame": 10, "opacity": 0.8, "scale": 0.0, "position": { "x": 100.0, "y": 200.0, "z": 0.0 } },
                        { "frame": 11, "opacity": 1.0, "scale": 0.0, "position": { "x": 150.0, "y": 250.0, "z": 0.0 } }
                    ]
                }
            }
        })
        .to_string(),
    )
    .unwrap();
    let layer_id = CapabilitiesCompositorEffectcraftBrushKeyframe::new()
        .apply_brush_keyframes_with_runner(
            &BrushKeyframesConfig {
                ecproj_path: &ecproj,
                importer: &importer,
                manifest_path: &manifest,
                fps: 30.0,
                fit_transform: (0.72, 0.0, 420.0),
                cross_axes: &std::collections::HashMap::new(),
            },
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
    let spatial = cmds
        .iter()
        .find(|cmd| cmd.get(1).map(String::as_str) == Some("keys.interpolation"))
        .expect("the brush position must use linear spatial interpolation");
    let spatial_params: serde_json::Value = serde_json::from_str(&spatial[3]).unwrap();
    assert_eq!(spatial_params["spatial"], "linear");
    assert_eq!(spatial_params["keys"].as_array().unwrap().len(), 2);
    let key_params: Vec<serde_json::Value> = cmds
        .iter()
        .filter(|c| c.get(1).map(String::as_str) == Some("prop.addKey"))
        .filter_map(|c| c.get(3).and_then(|p| serde_json::from_str(p).ok()))
        .collect();
    assert!(key_params.iter().any(|p| {
        p.get("path").and_then(serde_json::Value::as_str) == Some("transform/scale")
            // default cross = 200 * 0.72 = 144; scale = 144 / 2000 * 100 = 7.2
            && p.get("value")
                == Some(&serde_json::json!([144.0 / 2000.0 * 100.0, 144.0 / 2000.0 * 100.0, 100.0]))
    }));
    assert!(key_params.iter().any(|p| {
        p.get("path").and_then(serde_json::Value::as_str) == Some("transform/opacity")
            && (p.get("value").and_then(serde_json::Value::as_f64) == Some(80.0))
    }));
    assert!(key_params.iter().any(|p| {
        p.get("path").and_then(serde_json::Value::as_str) == Some("transform/opacity")
            && (p.get("value").and_then(serde_json::Value::as_f64) == Some(0.0))
    }));
}

#[test]
fn mask_reveal_plan_derives_sweep_from_motion_keyframes_when_brush_kfs_empty() {
    use psd_compositor::capabilities_compositor_mask_reveal::build_mask_reveal_plan;
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let motion_kfs = vec![
        MotionKeyframeVO::new(10, 100.0, 200.0, 1.0),
        MotionKeyframeVO::new(20, 300.0, 200.0, 1.0),
        MotionKeyframeVO::new(30, 500.0, 200.0, 1.0),
    ];
    let config = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Horizontal,
        fps: 30.0,
        shape_name: "BrushReveal_layer_2".to_owned(),
        roundedness: 100,
        fit_transform: (0.5, 40.0, 60.0),
        cross_axis_size: 120.0,
        position_y_anchor: 0.0,
        position_x_anchor: 0.0,
    };

    let plan = build_mask_reveal_plan(&motion_kfs, &[], &config)
        .expect("motion_keyframes-only plan must succeed without brush_keyframes");

    // No position or rect-size keyframes: the capsule is static and scale-driven.
    // Static position: pinned to the design corner via position_x_anchor /
    // position_y_anchor (both 0.0 in this test config).
    assert!((plan.static_pos[0] - (-60.0)).abs() < 1e-6);
    assert!((plan.static_pos[1] - 0.0).abs() < 1e-6);
    // Static size: full sweep width (40 + 500*0.5 - 90 = 200) × cross 120.
    assert!((plan.static_size[0] - 320.0).abs() < 1e-6);
    assert!((plan.static_size[1] - 120.0).abs() < 1e-6);
    // Scale keys: sweep axis (x) grows 0 -> 100 across the envelope; y stays 100.
    assert_eq!(plan.scale_keys.len(), 3);
    assert!(
        (plan.scale_keys[0].1[0] - 0.0).abs() < 1e-9,
        "scale.x starts at 0"
    );
    assert!(
        (plan.scale_keys[0].1[1] - 100.0).abs() < 1e-9,
        "scale.y stays 100"
    );
    // At frame 30: front = 40 + 500*0.5 = 290, progress = (290-90)/200 = 1.0.
    assert!(
        (plan.scale_keys[2].1[0] - 100.0).abs() < 1e-9,
        "scale.x ends at 100"
    );
    assert!(
        (plan.scale_keys[2].1[1] - 100.0).abs() < 1e-9,
        "scale.y stays 100"
    );
}

#[test]
fn mask_reveal_plan_brush_keyframes_modulate_cross_axis_size() {
    use psd_compositor::capabilities_compositor_mask_reveal::build_mask_reveal_plan;
    use psd_compositor::taxonomy_compositor_vo::{
        BrushKeyframeVO, MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 100.0, 200.0, 1.0),
        MotionKeyframeVO::new(30, 300.0, 200.0, 1.0),
    ];
    // Per-keyframe brush sizes (100.0 default) modulate the cross-axis at
    // `bk.size * fit_scale * BRUSH_OVERLAY_NORMALIZE`; non-positive sizes fall
    // back to the config's `cross_axis_size` so the capsule keeps a non-zero
    // cross-axis.
    let brush_kfs = vec![
        BrushKeyframeVO::new(0, 1.0, 200.0, 1.0),
        BrushKeyframeVO::new(30, 1.0, -5.0, 1.0),
    ];
    let config = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Horizontal,
        fps: 30.0,
        shape_name: "BrushReveal_b".to_owned(),
        roundedness: 100,
        fit_transform: (1.0, 0.0, 0.0),
        cross_axis_size: 120.0,
        position_y_anchor: 0.0,
        position_x_anchor: 0.0,
    };

    let plan = build_mask_reveal_plan(&motion_kfs, &brush_kfs, &config).expect("brush kf plan");
    // The reveal is scale-based: no rect-size keyframes; the cross-axis thickness
    // is fixed at config.cross_axis_size (120.0) and only transform/scale moves.
    assert!(
        (plan.static_size[1] - 120.0).abs() < 1e-6,
        "static cross-axis height"
    );
    // Static position x = position_x_anchor (0.0 in this test config).
    assert!(
        (plan.static_pos[0] - (-60.0)).abs() < 1e-6,
        "static left edge = position_x_anchor"
    );
    // Scale keys: one per motion keyframe; sweep axis (x) grows 0 -> 100.
    assert_eq!(plan.scale_keys.len(), 2);
    assert!(
        (plan.scale_keys[0].1[0] - 0.0).abs() < 1e-9,
        "scale.x starts at 0"
    );
    assert!(
        (plan.scale_keys[1].1[0] - 100.0).abs() < 1e-9,
        "scale.x ends at 100"
    );
}

#[test]
fn mask_reveal_plan_reverse_sweeps_grow_the_running_envelope() {
    use psd_compositor::capabilities_compositor_mask_reveal::build_mask_reveal_plan;
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let config = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Horizontal,
        fps: 30.0,
        shape_name: "BrushReveal_rev".to_owned(),
        roundedness: 100,
        fit_transform: (1.0, 0.0, 0.0),
        cross_axis_size: 100.0,
        position_y_anchor: 0.0,
        position_x_anchor: 0.0,
    };
    // Stroke backtracks: 0 -> 200 -> 100. The envelope stays [0, 200] so the
    // capsule never re-hides already-revealed pixels.
    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(10, 200.0, 0.0, 1.0),
        MotionKeyframeVO::new(20, 100.0, 0.0, 1.0),
    ];
    let plan = build_mask_reveal_plan(&motion_kfs, &[], &config).expect("reverse plan");
    // The running envelope keeps [0, 200]: even when the stroke backtracks to
    // 100, the front never retreats, so scale.x stays at 100 (200/200 * 100).
    assert!(
        (plan.scale_keys[1].1[0] - 100.0).abs() < 1e-9,
        "frame 10: front reached 200"
    );
    assert!(
        (plan.scale_keys[2].1[0] - 100.0).abs() < 1e-9,
        "frame 20: front stays at 200"
    );
    // Static position: left edge = position_x_anchor (0.0 in this test config),
    // top edge = position_y_anchor.
    assert!((plan.static_pos[0] - (-50.0)).abs() < 1e-6, "padded pivot");
    assert!(
        (plan.static_pos[1] - 0.0).abs() < 1e-6,
        "static top edge = position_y_anchor"
    );

    // Vertical reverse sweep: 0 -> 300 -> 150 keeps the envelope [0, 300].
    let vertical = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Vertical,
        ..config
    };
    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(10, 0.0, 300.0, 1.0),
        MotionKeyframeVO::new(20, 0.0, 150.0, 1.0),
    ];
    let plan = build_mask_reveal_plan(&motion_kfs, &[], &vertical).expect("vertical reverse");
    // Vertical forward (top→bottom, last.y >= first.y): scale.y keyframes
    // go 0 → -100. The running envelope keeps [0, 300], so even when the
    // stroke backtracks to 150, scale.y stays at -100 (front never retreats).
    assert!(
        (plan.scale_keys[1].1[1] - (-100.0)).abs() < 1e-9,
        "frame 10: front reached 300, scale.y at -100"
    );
    assert!(
        (plan.scale_keys[2].1[1] - (-100.0)).abs() < 1e-9,
        "frame 20: front stays at 300, scale.y stays -100"
    );
}

#[test]
fn mask_reveal_config_for_layer_picks_sweep_axis_from_bounds() {
    use psd_compositor::taxonomy_compositor_vo::{MotionKeyframeVO, SweepAxis};
    use psd_compositor::utility_effectcraft_runner::mask_reveal_config_for_layer;
    use serde_json::json;

    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(30, 100.0, 0.0, 1.0),
    ];
    let layers = vec![json!({"id": "layer_7", "bounds": {"width": 800.0, "height": 200.0}})];

    // Wide bounds (w >= h): horizontal sweep, cross = h * scale * 1.2.
    let cfg =
        mask_reveal_config_for_layer("layer_7", &layers, &motion_kfs, 30.0, (0.5, 10.0, 20.0));
    assert_eq!(cfg.sweep_axis, SweepAxis::Horizontal);
    assert!((cfg.cross_axis_size - 200.0 * 0.5 * 1.2).abs() < 1e-9);
    assert_eq!(cfg.shape_name, "BrushReveal_layer_7");
    assert_eq!(cfg.fps, 30.0);
    assert_eq!(cfg.fit_transform, (0.5, 10.0, 20.0));

    // Tall bounds (w < h): vertical sweep, cross = w * scale * 1.2.
    let layers = vec![json!({"id": "layer_7", "bounds": {"width": 200.0, "height": 800.0}})];
    let cfg =
        mask_reveal_config_for_layer("layer_7", &layers, &motion_kfs, 30.0, (0.5, 10.0, 20.0));
    assert_eq!(cfg.sweep_axis, SweepAxis::Vertical);
    assert!((cfg.cross_axis_size - 200.0 * 0.5 * 1.2).abs() < 1e-9);

    // Tiny designs retain their proportional brush diameter.
    let layers = vec![json!({"id": "layer_7", "bounds": {"width": 1.0, "height": 2.0}})];
    let cfg =
        mask_reveal_config_for_layer("layer_7", &layers, &motion_kfs, 30.0, (0.5, 10.0, 20.0));
    assert!((cfg.cross_axis_size - 0.6).abs() < 1e-9);
}

#[test]
fn mask_reveal_config_for_layer_falls_back_to_motion_kfs_when_bounds_missing() {
    use psd_compositor::taxonomy_compositor_vo::MotionKeyframeVO;
    use psd_compositor::taxonomy_compositor_vo::SweepAxis;
    use psd_compositor::utility_effectcraft_runner::mask_reveal_config_for_layer;

    // No matching manifest layer / no bounds: axis from first/last delta,
    // cross from the 200.0 * fit_scale fallback.
    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(30, 50.0, 500.0, 1.0),
    ];
    let cfg = mask_reveal_config_for_layer("layer_9", &[], &motion_kfs, 30.0, (2.0, 0.0, 0.0));
    assert_eq!(
        cfg.sweep_axis,
        SweepAxis::Vertical,
        "dy > dx must pick Vertical"
    );
    assert!((cfg.cross_axis_size - 200.0 * 2.0).abs() < 1e-9);

    // Horizontal delta dominates -> Horizontal axis.
    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(30, 500.0, 50.0, 1.0),
    ];
    let cfg = mask_reveal_config_for_layer("layer_9", &[], &motion_kfs, 30.0, (0.5, 0.0, 0.0));
    assert_eq!(cfg.sweep_axis, SweepAxis::Horizontal);
    assert!((cfg.cross_axis_size - 200.0 * 0.5).abs() < 1e-9);

    // Tiny fit_scale clamps the fallback to the 20.0 minimum.
    let motion_kfs = vec![MotionKeyframeVO::new(0, 0.0, 0.0, 1.0)];
    let cfg = mask_reveal_config_for_layer("layer_9", &[], &motion_kfs, 30.0, (0.01, 0.0, 0.0));
    assert!((cfg.cross_axis_size - 20.0).abs() < 1e-9);

    // Empty motion_kfs -> falls back to Horizontal without panicking.
    let cfg = mask_reveal_config_for_layer("layer_9", &[], &[], 30.0, (1.0, 0.0, 0.0));
    assert_eq!(cfg.sweep_axis, SweepAxis::Horizontal);
    assert!((cfg.cross_axis_size - 200.0).abs() < 1e-9);
}

#[test]
fn mask_reveal_plan_is_scale_based_with_static_position() {
    // The correct mask-reveal behavior:
    //  1) No keyframes on transform/position (x and y stay static).
    //  2) The capsule is placed at the corner starting point of the design.
    //  3) transform/scale.x is keyframed for a horizontal reveal,
    //     transform/scale.y is keyframed for a vertical reveal.
    use psd_compositor::capabilities_compositor_mask_reveal::build_mask_reveal_plan;
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 100.0, 200.0, 1.0),
        MotionKeyframeVO::new(15, 300.0, 200.0, 1.0),
        MotionKeyframeVO::new(30, 500.0, 200.0, 1.0),
    ];

    // Horizontal: sweep along X. Capsule height = cross-axis, static position at the
    // left corner; scale.x grows 0 -> 100 over the sweep.
    let hcfg = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Horizontal,
        fps: 30.0,
        shape_name: "H".to_owned(),
        roundedness: 100,
        fit_transform: (0.5, 40.0, 60.0),
        cross_axis_size: 120.0,
        position_y_anchor: 60.0,
        position_x_anchor: 0.0,
    };
    let plan = build_mask_reveal_plan(&motion_kfs, &[], &hcfg).expect("h plan");

    // Static position: pinned to the design corner via position_x_anchor (0.0)
    // and position_y_anchor (60.0). No moving position keyframes are emitted.
    assert!((plan.static_pos[0] - (-60.0)).abs() < 1e-6);
    assert!((plan.static_pos[1] - 60.0).abs() < 1e-6);
    // Static capsule size: full sweep width (290 - 90 = 200) and cross-axis 120.
    assert!((plan.static_size[0] - 320.0).abs() < 1e-6);
    assert!((plan.static_size[1] - 120.0).abs() < 1e-6);
    // Scale keys: one per motion keyframe; the sweep axis (x) grows 0 -> 100,
    // the other axis (y) stays 100.
    assert_eq!(plan.scale_keys.len(), motion_kfs.len());
    assert!(
        (plan.scale_keys[0].1[0] - 0.0).abs() < 1e-9,
        "scale.x starts at 0"
    );
    assert!(
        (plan.scale_keys[0].1[1] - 100.0).abs() < 1e-9,
        "scale.y stays 100"
    );
    let last = plan.scale_keys.last().expect("last scale key");
    assert!((last.1[0] - 100.0).abs() < 1e-9, "scale.x ends at 100");
    assert!((last.1[1] - 100.0).abs() < 1e-9, "scale.y stays 100");

    // Vertical: sweep along Y. Capsule width = cross-axis, static position at the
    // top corner; scale.y grows 0 -> 100, scale.x stays 100.
    let vcfg = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Vertical,
        fps: 30.0,
        shape_name: "V".to_owned(),
        roundedness: 100,
        fit_transform: (0.5, 40.0, 60.0),
        cross_axis_size: 120.0,
        position_y_anchor: 0.0,
        position_x_anchor: 80.0,
    };
    let vkfs = vec![
        MotionKeyframeVO::new(0, 200.0, 100.0, 1.0),
        MotionKeyframeVO::new(15, 200.0, 300.0, 1.0),
        MotionKeyframeVO::new(30, 200.0, 500.0, 1.0),
    ];
    let vplan = build_mask_reveal_plan(&vkfs, &[], &vcfg).expect("v plan");
    // Static position: pinned to the design corner via position_x_anchor (80.0)
    // and position_y_anchor (0.0).
    assert!((vplan.static_pos[0] - 80.0).abs() < 1e-6);
    assert!((vplan.static_pos[1] - (-60.0)).abs() < 1e-6);
    // Static size: cross-axis width 120, full sweep height (310 - 110 = 200).
    assert!((vplan.static_size[0] - 120.0).abs() < 1e-6);
    assert!((vplan.static_size[1] - 320.0).abs() < 1e-6);
    assert_eq!(vplan.scale_keys.len(), vkfs.len());
    assert!(
        (vplan.scale_keys[0].1[0] - 100.0).abs() < 1e-9,
        "scale.x stays 100"
    );
    // Vertical forward (top→bottom): scale.y keyframes go 0 → -100.
    assert!(
        (vplan.scale_keys[0].1[1] - 0.0).abs() < 1e-9,
        "scale.y starts at 0"
    );
    let vlast = vplan.scale_keys.last().expect("last scale key");
    assert!((vlast.1[0] - 100.0).abs() < 1e-9, "scale.x stays 100");
    assert!((vlast.1[1] - (-100.0)).abs() < 1e-9, "scale.y ends at -100");
}

#[test]
fn mask_reveal_config_covers_full_layer_height_for_horizontal_sweep() {
    // Regression: fixture-simple.psd layer_3 (bounds y=243 h=124, comp fit_scale=0.72,
    // offset_y=420). For a Horizontal sweep the capsule's top edge is anchored at the
    // layer's comp-space top, and the cross-axis (height) spans exactly the layer's
    // comp-space y-range (with a 1.2x safety margin), so no band of the design is
    // ever left un-revealed. The old bug pinned the capsule to the layer's *bottom*
    // edge, leaving the top ~53 comp-px permanently hidden.
    use psd_compositor::utility_effectcraft_runner::mask_reveal_config_for_layer;
    use serde_json::json;

    let fit_transform = (0.72, 0.0, 420.0);
    let layers = vec![json!({
        "id": "layer_3",
        "bounds": { "x": 707.0, "y": 243.0, "width": 287.0, "height": 124.0 }
    })];
    let cfg = mask_reveal_config_for_layer("layer_3", &layers, &[], 30.0, fit_transform);

    let layer_y0 = 243.0 * 0.72 + 420.0;
    let layer_y1 = (243.0 + 124.0) * 0.72 + 420.0;
    let layer_h_comp = layer_y1 - layer_y0;
    // Horizontal sweep: the capsule is centred vertically on the layer's
    // comp-space y-range, so position_y_anchor = centre y and cross-axis
    // (height) spans exactly the layer's comp-space y-range (with a 1.2x
    // safety margin). The capsule grows left→right from the layer's left
    // edge.
    let layer_y_center = (243.0 + 124.0 / 2.0) * 0.72 + 420.0;
    assert!(
        (cfg.position_y_anchor - layer_y_center).abs() < 1e-6,
        "position_y_anchor {} must equal layer comp-space centre y {}",
        cfg.position_y_anchor,
        layer_y_center
    );
    let cross = cfg.cross_axis_size;
    assert!(
        cross >= layer_h_comp,
        "cross_axis_size {cross} must cover the layer comp-space height {layer_h_comp}"
    );
}

#[test]
fn mask_reveal_plan_vertical_axis_preserves_nonzero_width() {
    use psd_compositor::capabilities_compositor_mask_reveal::build_mask_reveal_plan;
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 200.0, 100.0, 1.0),
        MotionKeyframeVO::new(15, 200.0, 500.0, 1.0),
    ];
    let config = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Vertical,
        fps: 30.0,
        shape_name: "BrushReveal_v".to_owned(),
        roundedness: 100,
        fit_transform: (1.0, 0.0, 0.0),
        cross_axis_size: 80.0,
        position_y_anchor: 0.0,
        position_x_anchor: 0.0,
    };

    let plan = build_mask_reveal_plan(&motion_kfs, &[], &config).expect("vertical plan");
    // Vertical sweep: static width = cross_axis_size (80.0), static height =
    // swept extent (500 - 100 = 400). Scale.y goes 0 → -100; scale.x stays 100.
    assert!(
        (plan.static_size[0] - 80.0).abs() < 1e-6,
        "static cross-axis width"
    );
    assert!(
        (plan.static_size[1] - 480.0).abs() < 1e-6,
        "static sweep extent"
    );
    assert!(
        (plan.scale_keys[0].1[1] - 0.0).abs() < 1e-9,
        "scale.y starts at 0"
    );
    assert!(
        (plan.scale_keys[1].1[1] - (-100.0)).abs() < 1e-9,
        "scale.y ends at -100"
    );
    assert!(
        (plan.scale_keys[1].1[0] - 100.0).abs() < 1e-9,
        "scale.x stays 100"
    );
}

#[test]
fn mask_reveal_rejects_invalid_config_and_propagates_subprocess_error() {
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftMaskRevealProtocol;
    use psd_compositor::taxonomy_compositor_vo::{
        LayerTarget, MotionKeyframeVO, RoundedRectRevealConfig,
    };

    let cap = CapabilitiesCompositorEffectcraftMaskReveal::new();
    let motion_kfs = vec![MotionKeyframeVO::new(0, 10.0, 20.0, 1.0)];

    // Empty motion_kfs -> Validation error.
    let err = cap
        .apply_mask_reveal(
            std::path::Path::new("/nonexistent.ecproj"),
            LayerTarget::Id(2),
            &[],
            &[],
            &RoundedRectRevealConfig::default(),
        )
        .unwrap_err();
    assert!(err.to_string().contains("motion keyframes"));

    // Zero cross_axis_size -> Validation error.
    let bad_cfg = RoundedRectRevealConfig {
        cross_axis_size: 0.0,
        ..RoundedRectRevealConfig::default()
    };
    let err = cap
        .apply_mask_reveal(
            std::path::Path::new("/nonexistent.ecproj"),
            LayerTarget::Id(2),
            &motion_kfs,
            &[],
            &bad_cfg,
        )
        .unwrap_err();
    assert!(err.to_string().contains("cross_axis_size"));

    // Nonexistent .ecproj -> CLI failure is propagated (not swallowed).
    let err = cap
        .apply_mask_reveal(
            std::path::Path::new("/tmp/definitely-missing-issue-634.ecproj"),
            LayerTarget::Id(2),
            &motion_kfs,
            &[],
            &RoundedRectRevealConfig::default(),
        )
        .unwrap_err();
    assert!(!err.to_string().is_empty());
}

#[test]
fn rounded_rect_reveal_config_validate_rejects_all_invalid_branches() {
    use psd_compositor::taxonomy_compositor_vo::RoundedRectRevealConfig;

    let cases: &[(&str, RoundedRectRevealConfig, &str)] = &[
        (
            "roundedness > 100",
            RoundedRectRevealConfig {
                roundedness: 101,
                ..RoundedRectRevealConfig::default()
            },
            "Roundedness",
        ),
        (
            "fps == 0.0",
            RoundedRectRevealConfig {
                fps: 0.0,
                ..RoundedRectRevealConfig::default()
            },
            "fps",
        ),
        (
            "fps < 0.0",
            RoundedRectRevealConfig {
                fps: -30.0,
                ..RoundedRectRevealConfig::default()
            },
            "fps",
        ),
        (
            "fps is NaN",
            RoundedRectRevealConfig {
                fps: f64::NAN,
                ..RoundedRectRevealConfig::default()
            },
            "fps",
        ),
        (
            "fps is INFINITY",
            RoundedRectRevealConfig {
                fps: f64::INFINITY,
                ..RoundedRectRevealConfig::default()
            },
            "fps",
        ),
        (
            "empty shape_name",
            RoundedRectRevealConfig {
                shape_name: String::new(),
                ..RoundedRectRevealConfig::default()
            },
            "shape layer name",
        ),
        (
            "whitespace shape_name",
            RoundedRectRevealConfig {
                shape_name: "   \t ".to_owned(),
                ..RoundedRectRevealConfig::default()
            },
            "shape layer name",
        ),
        (
            "cross_axis_size == 0.0",
            RoundedRectRevealConfig {
                cross_axis_size: 0.0,
                ..RoundedRectRevealConfig::default()
            },
            "cross_axis_size",
        ),
        (
            "cross_axis_size < 0.0",
            RoundedRectRevealConfig {
                cross_axis_size: -5.0,
                ..RoundedRectRevealConfig::default()
            },
            "cross_axis_size",
        ),
        (
            "cross_axis_size is NaN",
            RoundedRectRevealConfig {
                cross_axis_size: f64::NAN,
                ..RoundedRectRevealConfig::default()
            },
            "cross_axis_size",
        ),
        (
            "cross_axis_size is INFINITY",
            RoundedRectRevealConfig {
                cross_axis_size: f64::INFINITY,
                ..RoundedRectRevealConfig::default()
            },
            "cross_axis_size",
        ),
        (
            "fit_transform scale == 0.0",
            RoundedRectRevealConfig {
                fit_transform: (0.0, 0.0, 0.0),
                ..RoundedRectRevealConfig::default()
            },
            "fit_transform",
        ),
        (
            "fit_transform scale < 0.0",
            RoundedRectRevealConfig {
                fit_transform: (-1.0, 0.0, 0.0),
                ..RoundedRectRevealConfig::default()
            },
            "fit_transform",
        ),
        (
            "fit_transform scale is NaN",
            RoundedRectRevealConfig {
                fit_transform: (f64::NAN, 0.0, 0.0),
                ..RoundedRectRevealConfig::default()
            },
            "fit_transform",
        ),
        (
            "fit_transform scale is INFINITY",
            RoundedRectRevealConfig {
                fit_transform: (f64::INFINITY, 0.0, 0.0),
                ..RoundedRectRevealConfig::default()
            },
            "fit_transform",
        ),
        (
            "fit_transform offset_x is NaN",
            RoundedRectRevealConfig {
                fit_transform: (1.0, f64::NAN, 0.0),
                ..RoundedRectRevealConfig::default()
            },
            "fit_transform",
        ),
        (
            "fit_transform offset_y is INFINITY",
            RoundedRectRevealConfig {
                fit_transform: (1.0, 0.0, f64::INFINITY),
                ..RoundedRectRevealConfig::default()
            },
            "fit_transform",
        ),
    ];

    for (label, cfg, expected_substr) in cases {
        let err = cfg
            .validate()
            .expect_err(&format!("case '{label}' must fail validation"));
        assert!(
            err.contains(expected_substr),
            "case '{label}' error '{err}' did not contain '{expected_substr}'"
        );
    }
}

#[test]
fn mask_reveal_session_applies_shape_keyframes_and_track_matte_on_fake_transport() {
    use psd_compositor::capabilities_compositor_effectcraft_session::EffectcraftSession;
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
    use psd_compositor::contract_compositor_protocol::{
        ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSessionProtocol,
    };
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let mut session = EffectcraftSession::with_fake_transport();
    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 100.0, 200.0, 1.0),
        MotionKeyframeVO::new(15, 400.0, 200.0, 1.0),
    ];
    let config = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Horizontal,
        fps: 30.0,
        shape_name: "BrushReveal_layer_2".to_owned(),
        roundedness: 100,
        fit_transform: (0.72, 0.0, 420.0),
        cross_axis_size: 150.0,
        position_y_anchor: 0.0,
        position_x_anchor: 0.0,
    };

    let cap = CapabilitiesCompositorEffectcraftMaskReveal::new();
    let shape_id = cap
        .apply_mask_reveal_session(&mut session, "12", &motion_kfs, &[], &config)
        .expect("apply_mask_reveal_session");
    assert_eq!(shape_id, 100);

    let info = session.info().expect("info");
    let shapes = info["shapes"].as_array().expect("shapes recorded");
    assert_eq!(shapes.len(), 1);
    assert_eq!(shapes[0]["name"], "BrushReveal_layer_2");
    // EffectCraft position places the capsule's pivot on the design edge.
    // With position_x_anchor = 0.0 and position_y_anchor = 0.0, the pivot
    // sits at the comp-space origin; the anchor shifts the capsule's centre
    // to the interior so the shape's corner aligns with the pivot.
    assert_eq!(shapes[0]["size"], serde_json::json!([366.0, 150.0]));
    assert_eq!(shapes[0]["position"], serde_json::json!([-75.0, 0.0]));

    let mattes = info["track_mattes"]
        .as_array()
        .expect("track_mattes recorded");
    assert_eq!(mattes.len(), 1);
    assert_eq!(mattes[0]["layer"], 12);
    assert_eq!(mattes[0]["matte"], 100);
    assert_eq!(mattes[0]["kind"], "alpha");

    let kfs = info["keyframes"].as_array().expect("keyframes recorded");
    assert_eq!(kfs.len(), 5);
    for path in [
        "contents/group/contents/rect/roundness",
        "contents/group/contents/rect/size",
        "transform/position",
    ] {
        assert!(kfs.iter().any(|key| key["path"] == path));
    }

    // Error propagation: an unconnected (McpStdio) session fails with
    // NotConnected instead of panicking.
    let mut unconnected = EffectcraftSession::default();
    let err = cap
        .apply_mask_reveal_session(&mut unconnected, "12", &motion_kfs, &[], &config)
        .expect_err("unconnected session must propagate the exec error");
    assert!(err.to_string().contains("not connected"), "{err}");

    // Empty layer_id -> Validation error from parse_target_layer_value.
    let mut empty_session = EffectcraftSession::with_fake_transport();
    let err = cap
        .apply_mask_reveal_session(&mut empty_session, "   ", &motion_kfs, &[], &config)
        .expect_err("empty layer_id must fail validation");
    assert!(err.to_string().contains("numeric u32"), "{err}");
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
}

#[test]
fn bind_manifest_layer_by_name_matches_layer_or_raw_name_and_preserves_existing() {
    use psd_compositor::utility_effectcraft_runner::bind_manifest_layer_by_name;

    let manifest_layers = vec![
        serde_json::json!({ "id": "bg", "name": "Background" }),
        serde_json::json!({ "id": "ink", "name": "Ink_01" }),
        serde_json::json!({ "id": "", "name": "EmptyId" }),
        serde_json::json!({ "id": "unmatched", "name": "Other" }),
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
    );
    assert_eq!(mapping.get("bg"), Some(&1));

    // Matches `raw_name` ("Ink_01"), but must NOT overwrite existing mapping for "ink".
    bind_manifest_layer_by_name(&mut mapping, &manifest_layers, "Ink_01", "Ink", 2);
    assert_eq!(mapping.get("ink"), Some(&99));

    // Empty `id` is ignored even when name matches.
    bind_manifest_layer_by_name(&mut mapping, &manifest_layers, "EmptyId", "EmptyId", 3);
    assert!(!mapping.contains_key(""));
    assert!(!mapping.contains_key("unmatched"));
    assert_eq!(mapping.len(), 2);
}

#[test]
fn bind_fake_manifest_layer_fallback_handles_empty_preserves_existing_and_binds_unmapped() {
    use psd_compositor::utility_effectcraft_runner::bind_fake_manifest_layer_fallback;

    let manifest_layers = vec![
        serde_json::json!({ "id": "bg", "name": "Background" }),
        serde_json::json!({ "id": "ink", "name": "Ink" }),
        serde_json::json!({ "id": "", "name": "EmptyId" }),
    ];

    // No-op when `layer_mapping` is empty.
    let mut empty_mapping = HashMap::new();
    bind_fake_manifest_layer_fallback(&mut empty_mapping, &manifest_layers);
    assert!(empty_mapping.is_empty());

    // Preserves existing mapping and binds unmapped non-empty IDs to the existing layer id.
    let mut mapping = HashMap::new();
    mapping.insert("bg".to_owned(), 7);
    bind_fake_manifest_layer_fallback(&mut mapping, &manifest_layers);
    assert_eq!(mapping.get("bg"), Some(&7));
    assert_eq!(mapping.get("ink"), Some(&7));
    assert!(!mapping.contains_key(""));
    assert_eq!(mapping.len(), 2);
}

#[test]
fn camera_capability_degrades_on_empty_missing_and_malformed_manifests() {
    use psd_compositor::capabilities_compositor_camera::CapabilitiesCompositorEffectcraftCamera;
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftCameraProtocol;
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use serde_json::json;

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("camera-manifest.json");
    std::fs::write(
        &manifest_path,
        serde_json::to_string(&json!({
            "camera_keyframes": [
                {
                    "frame": 15,
                    "position": {"x": 1.0, "y": 2.0, "z": 3.0}
                }
            ]
        }))
        .unwrap(),
    )
    .unwrap();

    // Empty camera_keyframes succeeds without prop.addKey.
    let empty_manifest = dir.path().join("empty-camera.json");
    std::fs::write(&empty_manifest, r#"{"camera_keyframes": []}"#).unwrap();
    let mut empty_session = RecordingSession::with_camera_id(9);
    CapabilitiesCompositorEffectcraftCamera::new()
        .apply_camera_keyframes_from_manifest_session(&mut empty_session, &empty_manifest, 30.0)
        .expect("empty camera_keyframes");
    assert!(!empty_session.calls.iter().any(|(c, _)| c == "prop.addKey"));

    // Missing manifest is a no-op.
    let mut missing_session = RecordingSession::with_camera_id(9);
    CapabilitiesCompositorEffectcraftCamera::new()
        .apply_camera_keyframes_from_manifest_session(
            &mut missing_session,
            &dir.path().join("missing.json"),
            30.0,
        )
        .expect("missing manifest is skipped");
    assert!(missing_session.calls.is_empty());

    // Malformed JSON degrades to a no-op with a warning (no Validation error).
    let malformed = dir.path().join("malformed-camera.json");
    std::fs::write(&malformed, r#"{"camera_keyframes": ["#).unwrap();
    let mut malformed_session = RecordingSession::with_camera_id(9);
    CapabilitiesCompositorEffectcraftCamera::new()
        .apply_camera_keyframes_from_manifest_session(&mut malformed_session, &malformed, 30.0)
        .expect("malformed manifest must not fail the run");
    assert!(malformed_session.calls.is_empty());

    // Missing camera_keyframes array also degrades to a no-op.
    let no_array = dir.path().join("no-array-camera.json");
    std::fs::write(&no_array, r#"{"camera_keyframes": "foo"}"#).unwrap();
    let mut no_array_session = RecordingSession::with_camera_id(9);
    CapabilitiesCompositorEffectcraftCamera::new()
        .apply_camera_keyframes_from_manifest_session(&mut no_array_session, &no_array, 30.0)
        .expect("missing camera_keyframes array must not fail the run");
    assert!(no_array_session.calls.is_empty());

    // layer.newNull missing id returns Validation error.
    let mut no_id_session = RecordingSession::without_camera_id();
    let err = CapabilitiesCompositorEffectcraftCamera::new()
        .apply_camera_keyframes_from_manifest_session(&mut no_id_session, &manifest_path, 30.0)
        .expect_err("missing null id must fail");
    assert!(matches!(err, CompositorDomainError::Validation(_)));

    // prop.addKey failure propagates.
    let mut fail_key_session = RecordingSession::failing_on(9, "prop.addKey");
    let err = CapabilitiesCompositorEffectcraftCamera::new()
        .apply_camera_keyframes_from_manifest_session(&mut fail_key_session, &manifest_path, 30.0)
        .expect_err("prop.addKey failure must propagate");
    assert!(matches!(err, CompositorDomainError::Validation(msg) if msg.contains("prop.addKey")));
}

#[test]
fn camera_capability_ignores_legacy_camera_fields() {
    use psd_compositor::capabilities_compositor_camera::CapabilitiesCompositorEffectcraftCamera;
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftCameraProtocol;
    use serde_json::{Value, json};

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("camera-manifest.json");
    std::fs::write(
        &manifest_path,
        serde_json::to_string(&json!({
            "camera_keyframes": [
                {
                    "frame": 15,
                    "camera_position": {"x": 10.0, "y": -20.0, "z": 500.0},
                    "camera_orientation": {"x": 15.0, "y": -30.0, "z": 7.0},
                    "camera_pointofinterest": {"x": 1.0, "y": 2.0, "z": 3.0},
                    "camera_zoom": 1.5
                }
            ]
        }))
        .unwrap(),
    )
    .unwrap();

    let mut session = RecordingSession::with_camera_id(9);
    let applied = CapabilitiesCompositorEffectcraftCamera::new()
        .apply_camera_keyframes_from_manifest_session(&mut session, &manifest_path, 30.0)
        .expect("camera manifest");
    // Legacy entries carry no `position` key → nothing is applied.
    assert_eq!(applied, 0);
    assert!(
        !session.calls.iter().any(|(c, _)| c == "prop.addKey"),
        "no keyframes for legacy camera manifests"
    );
    let _ = Value::Null;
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
    let err = CapabilitiesCompositorEffectcraftImporter::enable_layer_switches_with(
        12,
        &mut |cmd, params| {
            switch_calls.push((cmd.to_owned(), params.clone()));
            if params.get("switch").and_then(|v| v.as_str()) == Some("motionBlur") {
                return Err(CompositorDomainError::Validation("mb failed".to_owned()));
            }
            Ok(json!({"ok": true}))
        },
    )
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
    let err = CapabilitiesCompositorEffectcraftBrushKeyframe::enable_brush_switches_with(
        21,
        &mut |_, _| {
            Err(CompositorDomainError::Validation(
                "brush switch err".to_owned(),
            ))
        },
    )
    .expect_err("brush switch failure must propagate");
    assert!(
        matches!(err, CompositorDomainError::Validation(msg) if msg.contains("brush switch err"))
    );

    // 3a. The drag path's new CLI `layer.rename` fatal propagation: a failing
    // rename must fail the whole apply (the `?` in `enable_cursor_switches`).
    use psd_compositor::capabilities_compositor_drag_keyframe::CapabilitiesCompositorEffectcraftDragKeyframe;
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftImporterProtocol;

    struct OkImporter;
    impl ICompositorEffectcraftImporterProtocol for OkImporter {
        fn import_media(
            &self,
            _: &Path,
            _: &Path,
            _: &str,
            _: bool,
        ) -> Result<u32, CompositorDomainError> {
            Ok(42)
        }
        fn import_shared_assets(
            &self,
            _: &Path,
            _: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }
        fn import_psd_with_shared_assets(
            &self,
            _: &Path,
            _: &Path,
            _: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }
        fn import_psd_layers(
            &self,
            _: &Path,
            _: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }
        fn imported_comp_size(&self, _: &Path) -> Result<(f64, f64), CompositorDomainError> {
            Ok((1080.0, 1920.0))
        }
    }

    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj = dir.path().join("test.ecproj");
    let manifest_path = dir.path().join("drag-manifest.json");
    std::fs::write(
        &manifest_path,
        serde_json::json!({
            "drag_layers": {
                "layer_1": {
                    "name": "layer_1",
                    "animation_type": "drag",
                    "layer_id": "layer_1",
                    "keyframes": [{ "frame": 1, "opacity": 1.0, "scale": 0.0, "position": { "x": 1.0, "y": 2.0, "z": 0.0 } }]
                }
            }
        })
        .to_string(),
    )
    .unwrap();
    let mut layer_mapping = HashMap::new();
    layer_mapping.insert("layer_1".to_owned(), 5);
    let err = CapabilitiesCompositorEffectcraftDragKeyframe::apply_drag_keyframes_with_runner(
        &ecproj,
        &OkImporter,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        |_ecproj, args| {
            let cmd = args.get(1).copied().unwrap_or_default();
            match cmd {
                "layer.addItem" => Ok(json!({ "result": { "id": 99 } })),
                "layer.rename" => Err(CompositorDomainError::Validation(
                    "rename failed".to_owned(),
                )),
                _ => Ok(json!({ "ok": true })),
            }
        },
    )
    .unwrap_err();
    assert!(
        err.to_string().contains("rename failed"),
        "a failing CLI layer.rename must fail the whole drag apply: {err}"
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
        ..RoundedRectRevealConfig::default()
    };
    let mut matte_layer_seen = None;
    let shape_id = CapabilitiesCompositorEffectcraftMaskReveal::apply_mask_reveal_with(
        LayerTarget::Name("007"),
        &motion,
        &brush,
        &cfg,
        |cmd, params| match cmd {
            "layer.newShape" => Ok(json!({"layer": 88})),
            "prop.toggleAnimation" => Err(CompositorDomainError::Validation(
                "already animated".to_owned(),
            )),
            "layer.setTrackMatte" => {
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
        &cfg,
        |cmd, _| match cmd {
            "layer.newShape" => Ok(json!({"layer": 88})),
            "layer.setTrackMatte" => {
                Err(CompositorDomainError::Validation("matte failed".to_owned()))
            }
            _ => Ok(json!({"ok": true})),
        },
    )
    .expect_err("layer.setTrackMatte failure must propagate");
    assert!(matches!(err, CompositorDomainError::Validation(msg) if msg.contains("matte failed")));
}

// PR3: pin that all four `layer.setSwitch` call sites send the plural
// `layers` param (distinct from the fake's dual-acceptance behaviour).
#[test]
fn all_layer_set_switch_call_sites_send_plural_layers_param() {
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use psd_compositor::utility_effectcraft_motion_blur::MOTION_BLUR_SWITCHES;
    use psd_compositor::utility_effectcraft_motion_blur::enable_motion_blur_switches;
    use psd_compositor::utility_effectcraft_motion_blur::enable_motion_blur_switches_cli;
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
    enable_motion_blur_switches(5, mb_recorder).expect("motionBlur session switches");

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
            Some(&json!(true)),
            "setSwitch must enable (value=true): {params}"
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
    enable_motion_blur_switches_cli(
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

#[test]
fn apply_drag_keyframes_imports_cursor_and_animates_position_and_opacity() {
    use psd_compositor::capabilities_compositor_drag_keyframe::CapabilitiesCompositorEffectcraftDragKeyframe;
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftImporterProtocol;
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use serde_json::{Value, json};
    use std::sync::{Arc, Mutex};

    struct RecordingImporter {
        imported: Arc<Mutex<Vec<(String, String, bool)>>>,
    }
    impl ICompositorEffectcraftImporterProtocol for RecordingImporter {
        fn import_media(
            &self,
            _ecproj_path: &Path,
            media_path: &Path,
            import_as: &str,
            add_to_comp: bool,
        ) -> Result<u32, CompositorDomainError> {
            self.imported.lock().unwrap().push((
                media_path.display().to_string(),
                import_as.to_owned(),
                add_to_comp,
            ));
            Ok(42)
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
            Ok(HashMap::new())
        }

        fn imported_comp_size(&self, _: &Path) -> Result<(f64, f64), CompositorDomainError> {
            Ok((1080.0, 1920.0))
        }
    }

    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj_path = dir.path().join("test.ecproj");
    let manifest_path = dir.path().join("drag-manifest.json");
    std::fs::write(
        &manifest_path,
        json!({
            "drag_layers": {
                "Layer 1": {
                    "name": "layer_1",
                    "animation_type": "drag",
                    "layer_id": "layer_1",
                    "keyframes": [
                        { "frame": 10, "opacity": 1.0, "scale": 0.0, "position": { "x": 100.0, "y": 200.0, "z": 0.0 } },
                        { "frame": 20, "opacity": 1.0, "scale": 0.0, "position": { "x": 300.0, "y": 400.0, "z": 0.0 } }
                    ]
                },
                "Layer 2": {
                    "name": "layer_2",
                    "animation_type": "drag",
                    "layer_id": "layer_2",
                    "keyframes": [
                        { "frame": 30, "opacity": 1.0, "scale": 0.0, "position": { "x": 500.0, "y": 600.0, "z": 0.0 } }
                    ]
                }
            }
        })
        .to_string(),
    )
    .expect("write drag manifest");

    let mut layer_mapping = HashMap::new();
    layer_mapping.insert("layer_1".to_owned(), 5);
    layer_mapping.insert("layer_2".to_owned(), 6);

    let imported = Arc::new(Mutex::new(Vec::new()));
    let importer = RecordingImporter {
        imported: Arc::clone(&imported),
    };
    let mut commands: Vec<(String, Value)> = Vec::new();
    let cursor_map =
        CapabilitiesCompositorEffectcraftDragKeyframe::apply_drag_keyframes_with_runner(
            &ecproj_path,
            &importer,
            &layer_mapping,
            &manifest_path,
            30.0,
            (0.5, 10.0, 20.0),
            |_ecproj, args| {
                let cmd = args.get(1).copied().unwrap_or_default().to_owned();
                // Find `--params` explicitly so a positional layout shift is
                // caught instead of silently reading the wrong string.
                let params_idx = args
                    .iter()
                    .position(|&a| a == "--params")
                    .unwrap_or_else(|| panic!("CLI call is missing --params flag: {args:?}"));
                let params_str = args
                    .get(params_idx + 1)
                    .copied()
                    .unwrap_or_else(|| panic!("CLI --params flag has no value: {args:?}"));
                let params: Value = serde_json::from_str(params_str)
                    .unwrap_or_else(|e| panic!("invalid --params JSON: {params_str}: {e}"));
                commands.push((cmd.clone(), params));
                if cmd == "layer.addItem" {
                    Ok(json!({"result": {"id": 99}}))
                } else {
                    Ok(json!({"ok": true}))
                }
            },
        )
        .expect("apply_drag_keyframes_with_runner");

    assert_eq!(cursor_map.get("layer_1"), Some(&99));
    assert_eq!(cursor_map.get("layer_2"), Some(&99));
    let imported_guard = imported.lock().unwrap();
    assert_eq!(imported_guard.len(), 1, "cursor.png imported once");
    assert!(imported_guard[0].0.ends_with("cursor.png"));
    assert_eq!(imported_guard[0].1, "footage");
    assert!(!imported_guard[0].2);

    assert!(commands.iter().any(|(cmd, p)| {
        cmd == "layer.addItem" && p.get("item").and_then(Value::as_u64) == Some(42)
    }));
    assert!(commands.iter().any(|(cmd, p)| {
        cmd == "layer.setSwitch"
            && p.get("layers")
                .and_then(Value::as_array)
                .is_some_and(|a| a.first() == Some(&json!(99)))
            && p.get("switch").and_then(Value::as_str) == Some("threeD")
            && p.get("value").and_then(Value::as_bool) == Some(true)
    }));
    assert!(commands.iter().any(|(cmd, p)| {
        cmd == "layer.setSwitch"
            && p.get("layers")
                .and_then(Value::as_array)
                .is_some_and(|a| a.first() == Some(&json!(99)))
            && p.get("switch").and_then(Value::as_str) == Some("motionBlur")
            && p.get("value").and_then(Value::as_bool) == Some(true)
    }));
    assert!(commands.iter().any(|(cmd, p)| {
        cmd == "layer.rename"
            && p.get("layer").and_then(Value::as_u64) == Some(99)
            && p.get("name").and_then(Value::as_str) == Some("cursor")
    }));

    // Target layers (5, 6) and cursor layer (99) receive fitted transform/position keyframes.
    for (target, expected_count) in [(5_u64, 2_usize), (6_u64, 1_usize), (99_u64, 3_usize)] {
        let pos_kfs: Vec<&Value> = commands
            .iter()
            .filter_map(|(cmd, p)| {
                (cmd == "prop.addKey"
                    && p.get("layer").and_then(Value::as_u64) == Some(target)
                    && p.get("path").and_then(Value::as_str) == Some("transform/position"))
                .then_some(p)
            })
            .collect();
        assert_eq!(pos_kfs.len(), expected_count, "layer {target} position kfs");
        if target == 5 || target == 99 {
            assert!(
                (pos_kfs[0].get("time").and_then(Value::as_f64).unwrap() - 10.0 / 30.0).abs()
                    < 1e-9
            );
            assert_eq!(pos_kfs[0].get("value"), Some(&json!([60.0, 120.0, 0.0])));
            assert!(
                (pos_kfs[1].get("time").and_then(Value::as_f64).unwrap() - 20.0 / 30.0).abs()
                    < 1e-9
            );
            assert_eq!(pos_kfs[1].get("value"), Some(&json!([160.0, 220.0, 0.0])));
        }
        if target == 6 {
            assert!(
                (pos_kfs[0].get("time").and_then(Value::as_f64).unwrap() - 30.0 / 30.0).abs()
                    < 1e-9
            );
            assert_eq!(pos_kfs[0].get("value"), Some(&json!([260.0, 320.0, 0.0])));
        }
    }
    // Cursor layer (99) receives opacity keyframes for window 1 [10..20] and window 2 [30..30].
    let opacity_kfs: Vec<(f64, f64)> = commands
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("layer").and_then(Value::as_u64) == Some(99)
                && p.get("path").and_then(Value::as_str) == Some("transform/opacity")
        })
        .map(|(_, p)| {
            (
                p.get("time").and_then(Value::as_f64).unwrap_or(-1.0),
                p.get("value").and_then(Value::as_f64).unwrap_or(-1.0),
            )
        })
        .collect();
    assert_eq!(opacity_kfs.len(), 7);
    assert!((opacity_kfs[0].0 - 9.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[0].1 - 0.0).abs() < 1e-9);
    assert!((opacity_kfs[1].0 - 10.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[1].1 - 100.0).abs() < 1e-9);
    assert!((opacity_kfs[2].0 - 20.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[2].1 - 100.0).abs() < 1e-9);
    assert!((opacity_kfs[3].0 - 21.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[3].1 - 0.0).abs() < 1e-9);
    assert!((opacity_kfs[4].0 - 29.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[4].1 - 0.0).abs() < 1e-9);
    assert!((opacity_kfs[5].0 - 30.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[5].1 - 100.0).abs() < 1e-9);
    assert!((opacity_kfs[6].0 - 31.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[6].1 - 0.0).abs() < 1e-9);
}

#[test]
fn apply_drag_keyframes_empty_manifest_skips_cursor_import() {
    use psd_compositor::capabilities_compositor_drag_keyframe::CapabilitiesCompositorEffectcraftDragKeyframe;
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftImporterProtocol;
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use serde_json::json;
    use std::sync::atomic::{AtomicUsize, Ordering};

    struct CountingImporter(AtomicUsize);
    impl ICompositorEffectcraftImporterProtocol for CountingImporter {
        fn import_media(
            &self,
            _: &Path,
            _: &Path,
            _: &str,
            _: bool,
        ) -> Result<u32, CompositorDomainError> {
            self.0.fetch_add(1, Ordering::SeqCst);
            Ok(1)
        }
        fn import_shared_assets(
            &self,
            _: &Path,
            _: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }
        fn import_psd_with_shared_assets(
            &self,
            _: &Path,
            _: &Path,
            _: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }
        fn import_psd_layers(
            &self,
            _: &Path,
            _: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }

        fn imported_comp_size(&self, _: &Path) -> Result<(f64, f64), CompositorDomainError> {
            Ok((1080.0, 1920.0))
        }
    }

    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj = dir.path().join("test.ecproj");
    let mut layer_mapping = HashMap::new();
    layer_mapping.insert("layer_1".to_owned(), 5);

    for payload in [
        json!({ "drag_layers": {} }),
        json!({ "drag_layers": { "layer_1": { "name": "layer_1", "layer_id": "layer_1", "animation_type": "drag", "keyframes": [] } } }),
    ] {
        let manifest_path = dir.path().join("drag-manifest.json");
        std::fs::write(&manifest_path, payload.to_string()).unwrap();
        let importer = CountingImporter(AtomicUsize::new(0));
        let mut runner_calls = 0_usize;
        let map = CapabilitiesCompositorEffectcraftDragKeyframe::apply_drag_keyframes_with_runner(
            &ecproj,
            &importer,
            &layer_mapping,
            &manifest_path,
            30.0,
            (1.0, 0.0, 0.0),
            |_, _| {
                runner_calls += 1;
                Ok(json!({}))
            },
        )
        .expect("empty manifest succeeds");
        assert!(map.is_empty());
        assert_eq!(importer.0.load(Ordering::SeqCst), 0);
        assert_eq!(runner_calls, 0);
    }
}

#[test]
fn apply_drag_keyframes_coalesces_adjacent_and_zero_start_windows() {
    use psd_compositor::capabilities_compositor_drag_keyframe::CapabilitiesCompositorEffectcraftDragKeyframe;
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftImporterProtocol;
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use serde_json::{Value, json};

    struct OkImporter;
    impl ICompositorEffectcraftImporterProtocol for OkImporter {
        fn import_media(
            &self,
            _: &Path,
            _: &Path,
            _: &str,
            _: bool,
        ) -> Result<u32, CompositorDomainError> {
            Ok(42)
        }
        fn import_shared_assets(
            &self,
            _: &Path,
            _: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }
        fn import_psd_with_shared_assets(
            &self,
            _: &Path,
            _: &Path,
            _: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }
        fn import_psd_layers(
            &self,
            _: &Path,
            _: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }

        fn imported_comp_size(&self, _: &Path) -> Result<(f64, f64), CompositorDomainError> {
            Ok((1080.0, 1920.0))
        }
    }

    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj = dir.path().join("test.ecproj");
    let manifest_path = dir.path().join("drag-manifest.json");
    // Adjacent windows [0..5] and [6..10] must coalesce into [0..10] with no frame-5 clobber.
    std::fs::write(
        &manifest_path,
        json!({
            "drag_layers": {
                "layer_1": {
                    "name": "layer_1",
                    "animation_type": "drag",
                    "layer_id": "layer_1",
                    "keyframes": [
                        { "frame": 0, "opacity": 1.0, "scale": 0.0, "position": { "x": 10.0, "y": 10.0, "z": 0.0 } },
                        { "frame": 5, "opacity": 1.0, "scale": 0.0, "position": { "x": 20.0, "y": 20.0, "z": 0.0 } }
                    ]
                },
                "layer_2": {
                    "name": "layer_2",
                    "animation_type": "drag",
                    "layer_id": "layer_2",
                    "keyframes": [
                        { "frame": 6, "opacity": 1.0, "scale": 0.0, "position": { "x": 30.0, "y": 30.0, "z": 0.0 } },
                        { "frame": 10, "opacity": 1.0, "scale": 0.0, "position": { "x": 40.0, "y": 40.0, "z": 0.0 } }
                    ]
                }
            }
        })
        .to_string(),
    )
    .unwrap();

    let mut layer_mapping = HashMap::new();
    layer_mapping.insert("layer_1".to_owned(), 5);
    layer_mapping.insert("layer_2".to_owned(), 6);

    let mut commands: Vec<(String, Value)> = Vec::new();
    CapabilitiesCompositorEffectcraftDragKeyframe::apply_drag_keyframes_with_runner(
        &ecproj,
        &OkImporter,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        |_, args| {
            let cmd = args.get(1).copied().unwrap_or_default().to_owned();
            // Find `--params` explicitly so a positional layout shift is
            // caught instead of silently reading the wrong string.
            let params_idx = args
                .iter()
                .position(|&a| a == "--params")
                .unwrap_or_else(|| panic!("CLI call is missing --params flag: {args:?}"));
            let params_str = args
                .get(params_idx + 1)
                .copied()
                .unwrap_or_else(|| panic!("CLI --params flag has no value: {args:?}"));
            let params: Value = serde_json::from_str(params_str)
                .unwrap_or_else(|e| panic!("invalid --params JSON: {params_str}: {e}"));
            commands.push((cmd.clone(), params));
            if cmd == "layer.addItem" {
                Ok(json!({"result": {"id": 99}}))
            } else {
                Ok(json!({"ok": true}))
            }
        },
    )
    .expect("coalesced windows");

    let opacity_kfs: Vec<(f64, f64)> = commands
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("layer").and_then(Value::as_u64) == Some(99)
                && p.get("path").and_then(Value::as_str) == Some("transform/opacity")
        })
        .map(|(_, p)| {
            (
                p.get("time").and_then(Value::as_f64).unwrap_or(-1.0),
                p.get("value").and_then(Value::as_f64).unwrap_or(-1.0),
            )
        })
        .collect();
    assert_eq!(opacity_kfs.len(), 3);
    assert!((opacity_kfs[0].0 - 0.0).abs() < 1e-9);
    assert!((opacity_kfs[0].1 - 100.0).abs() < 1e-9);
    assert!((opacity_kfs[1].0 - 10.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[1].1 - 100.0).abs() < 1e-9);
    assert!((opacity_kfs[2].0 - 11.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[2].1 - 0.0).abs() < 1e-9);
}

#[test]
fn apply_drag_keyframes_validates_unknown_layer_and_propagates_errors() {
    use psd_compositor::capabilities_compositor_drag_keyframe::CapabilitiesCompositorEffectcraftDragKeyframe;
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftImporterProtocol;
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use serde_json::json;
    use std::sync::atomic::{AtomicUsize, Ordering};

    struct ConfigurableImporter {
        calls: AtomicUsize,
        fail: bool,
    }
    impl ICompositorEffectcraftImporterProtocol for ConfigurableImporter {
        fn import_media(
            &self,
            _: &Path,
            _: &Path,
            _: &str,
            _: bool,
        ) -> Result<u32, CompositorDomainError> {
            self.calls.fetch_add(1, Ordering::SeqCst);
            if self.fail {
                Err(CompositorDomainError::Validation(
                    "EffectCraft import returned no item ID".to_owned(),
                ))
            } else {
                Ok(42)
            }
        }
        fn import_shared_assets(
            &self,
            _: &Path,
            _: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }
        fn import_psd_with_shared_assets(
            &self,
            _: &Path,
            _: &Path,
            _: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }
        fn import_psd_layers(
            &self,
            _: &Path,
            _: &Path,
        ) -> Result<HashMap<String, u32>, CompositorDomainError> {
            Ok(HashMap::new())
        }

        fn imported_comp_size(&self, _: &Path) -> Result<(f64, f64), CompositorDomainError> {
            Ok((1080.0, 1920.0))
        }
    }

    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj = dir.path().join("test.ecproj");
    let manifest_path = dir.path().join("drag-manifest.json");
    let mut layer_mapping = HashMap::new();
    layer_mapping.insert("layer_1".to_owned(), 5);

    // 1. Unknown layer id fails up front before import_media is called.
    std::fs::write(
        &manifest_path,
        json!({
            "drag_layers": {
                "layer_1": { "name": "layer_1", "layer_id": "layer_1", "animation_type": "drag", "keyframes": [{ "frame": 1, "opacity": 1.0, "scale": 0.0, "position": { "x": 1.0, "y": 2.0, "z": 0.0 } }] },
                "missing_layer": { "name": "missing_layer", "layer_id": "missing_layer", "animation_type": "drag", "keyframes": [{ "frame": 2, "opacity": 1.0, "scale": 0.0, "position": { "x": 3.0, "y": 4.0, "z": 0.0 } }] }
            }
        })
        .to_string(),
    )
    .unwrap();
    let importer = ConfigurableImporter {
        calls: AtomicUsize::new(0),
        fail: false,
    };
    let err = CapabilitiesCompositorEffectcraftDragKeyframe::apply_drag_keyframes_with_runner(
        &ecproj,
        &importer,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        |_, _| Ok(json!({})),
    )
    .unwrap_err();
    assert!(err.to_string().contains("unknown layer id: missing_layer"));
    assert_eq!(importer.calls.load(Ordering::SeqCst), 0);

    // 2. import_media error wraps with cursor.png context.
    std::fs::write(
        &manifest_path,
        json!({
            "drag_layers": { "layer_1": { "name": "layer_1", "layer_id": "layer_1", "animation_type": "drag", "keyframes": [{ "frame": 1, "opacity": 1.0, "scale": 0.0, "position": { "x": 1.0, "y": 2.0, "z": 0.0 } }] } }
        })
        .to_string(),
    )
    .unwrap();
    let failing_importer = ConfigurableImporter {
        calls: AtomicUsize::new(0),
        fail: true,
    };
    let err = CapabilitiesCompositorEffectcraftDragKeyframe::apply_drag_keyframes_with_runner(
        &ecproj,
        &failing_importer,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        |_, _| Ok(json!({})),
    )
    .unwrap_err();
    assert!(err.to_string().contains("cursor.png"));

    // 3. layer.addItem missing id fails.
    let ok_importer = ConfigurableImporter {
        calls: AtomicUsize::new(0),
        fail: false,
    };
    let err = CapabilitiesCompositorEffectcraftDragKeyframe::apply_drag_keyframes_with_runner(
        &ecproj,
        &ok_importer,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        |_, _| Ok(json!({})),
    )
    .unwrap_err();
    assert!(err.to_string().contains("returned no layer id"));

    // 4. Invalid JSON fails.
    std::fs::write(&manifest_path, "{not-json").unwrap();
    let err = CapabilitiesCompositorEffectcraftDragKeyframe::apply_drag_keyframes_with_runner(
        &ecproj,
        &ok_importer,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        |_, _| Ok(json!({})),
    )
    .unwrap_err();
    assert!(err.to_string().contains("Invalid drag manifest JSON"));

    // 5. A failing `layer.setSwitch` mid-drag propagates (the `?` in
    // `enable_cursor_switches`) instead of silently no-op'ing the switches.
    std::fs::write(
        &manifest_path,
        json!({
            "drag_layers": { "layer_1": { "name": "layer_1", "layer_id": "layer_1", "animation_type": "drag", "keyframes": [{ "frame": 1, "opacity": 1.0, "scale": 0.0, "position": { "x": 1.0, "y": 2.0, "z": 0.0 } }] } }
        })
        .to_string(),
    )
    .unwrap();
    let err = CapabilitiesCompositorEffectcraftDragKeyframe::apply_drag_keyframes_with_runner(
        &ecproj,
        &ok_importer,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        |_ecproj, args| {
            let cmd = args.get(1).copied().unwrap_or_default();
            match cmd {
                "layer.addItem" => Ok(json!({ "result": { "id": 99 } })),
                "layer.setSwitch" => Err(CompositorDomainError::Validation(
                    "switch failed".to_owned(),
                )),
                _ => Ok(json!({ "ok": true })),
            }
        },
    )
    .unwrap_err();
    assert!(
        err.to_string().contains("switch failed"),
        "a failing layer.setSwitch must fail the whole drag apply: {err}"
    );
}

#[test]
fn session_apply_drag_manifest_imports_cursor_and_animates_position_and_opacity() {
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use psd_compositor::taxonomy_compositor_vo::LayerId;
    use psd_compositor::utility_effectcraft_runner::session_apply_drag_manifest;
    use psd_shared::EffectcraftTransportConfig;
    use serde_json::{Value, json};

    #[derive(Default)]
    struct RecordingDragSession {
        cursor_imports: usize,
        calls: Vec<(String, Value)>,
    }
    impl ICompositorEffectcraftSessionProtocol for RecordingDragSession {
        fn connect(&mut self, _: EffectcraftTransportConfig) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn exec(&mut self, command: &str, params: Value) -> Result<Value, CompositorDomainError> {
            self.calls.push((command.to_owned(), params));
            Ok(json!({"ok": true}))
        }
        fn batch(&mut self, _: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
            Ok(vec![])
        }
        fn info(&mut self) -> Result<Value, CompositorDomainError> {
            Ok(json!({}))
        }
        fn save(&mut self, _: &Path) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn close(&mut self) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn restore_layer_anchor(
            &mut self,
            _: u64,
            _: usize,
            _: u32,
        ) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn import_brush_overlay(&mut self) -> Result<LayerId, CompositorDomainError> {
            Ok(LayerId::new("1".to_owned()))
        }
        fn import_cursor_overlay(&mut self) -> Result<LayerId, CompositorDomainError> {
            self.cursor_imports += 1;
            Ok(LayerId::new("88".to_owned()))
        }
    }

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("drag-manifest.json");
    std::fs::write(
        &manifest_path,
        json!({
            "drag_layers": {
                "layer_1": {
                    "name": "layer_1",
                    "animation_type": "drag",
                    "layer_id": "layer_1",
                    "keyframes": [
                        { "frame": 0, "opacity": 1.0, "scale": 0.0, "position": { "x": 10.0, "y": 20.0, "z": 0.0 } },
                        { "frame": 5, "opacity": 1.0, "scale": 0.0, "position": { "x": 50.0, "y": 60.0, "z": 0.0 } }
                    ]
                },
                "layer_2": {
                    "name": "layer_2",
                    "animation_type": "drag",
                    "layer_id": "layer_2",
                    "keyframes": [
                        { "frame": 10, "opacity": 1.0, "scale": 0.0, "position": { "x": 100.0, "y": 120.0, "z": 0.0 } }
                    ]
                }
            }
        })
        .to_string(),
    )
    .expect("write drag manifest");

    let mut layer_mapping = HashMap::new();
    layer_mapping.insert("layer_1".to_owned(), 3);
    layer_mapping.insert("layer_2".to_owned(), 4);

    let mut session = RecordingDragSession::default();
    session_apply_drag_manifest(
        &mut session,
        &layer_mapping,
        &manifest_path,
        30.0,
        (0.5, 10.0, 20.0),
        &std::collections::HashMap::new(),
    )
    .expect("session_apply_drag_manifest");

    assert_eq!(session.cursor_imports, 1, "cursor overlay imported once");

    for (layer, expected_positions) in [
        (
            3_u64,
            vec![
                (0.0, json!([15.0, 30.0, 0.0])),
                (5.0 / 30.0, json!([35.0, 50.0, 0.0])),
            ],
        ),
        (4_u64, vec![(10.0 / 30.0, json!([60.0, 80.0, 0.0]))]),
        (
            88_u64,
            vec![
                (0.0, json!([15.0, 30.0, 0.0])),
                (5.0 / 30.0, json!([35.0, 50.0, 0.0])),
                (10.0 / 30.0, json!([60.0, 80.0, 0.0])),
            ],
        ),
    ] {
        let pos_kfs: Vec<(f64, &Value)> = session
            .calls
            .iter()
            .filter(|(cmd, p)| {
                cmd == "prop.addKey"
                    && p.get("layer").and_then(Value::as_u64) == Some(layer)
                    && p.get("path").and_then(Value::as_str) == Some("transform/position")
            })
            .map(|(_, p)| {
                (
                    p.get("time").and_then(Value::as_f64).unwrap_or(-1.0),
                    p.get("value").unwrap(),
                )
            })
            .collect();
        assert_eq!(pos_kfs.len(), expected_positions.len(), "layer {layer}");
        for ((actual_t, actual_v), (exp_t, exp_v)) in pos_kfs.iter().zip(&expected_positions) {
            assert!((actual_t - exp_t).abs() < 1e-9);
            assert_eq!(*actual_v, exp_v);
        }
    }

    let cursor_opacity_kfs: Vec<(f64, f64)> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("layer").and_then(Value::as_u64) == Some(88)
                && p.get("path").and_then(Value::as_str) == Some("transform/opacity")
        })
        .map(|(_, p)| {
            (
                p.get("time").and_then(Value::as_f64).unwrap_or(-1.0),
                p.get("value").and_then(Value::as_f64).unwrap_or(-1.0),
            )
        })
        .collect();
    // Window 1 [0..5]: 0->100, 5->100, 6->0 (no negative pre-frame since first_frame == 0).
    // Window 2 [10..10]: 9->0, 10->100, 11->0.
    assert_eq!(cursor_opacity_kfs.len(), 6);
    assert!((cursor_opacity_kfs[0].0 - 0.0).abs() < 1e-9);
    assert!((cursor_opacity_kfs[0].1 - 100.0).abs() < 1e-9);
    assert!((cursor_opacity_kfs[1].0 - 5.0 / 30.0).abs() < 1e-9);
    assert!((cursor_opacity_kfs[1].1 - 100.0).abs() < 1e-9);
    assert!((cursor_opacity_kfs[2].0 - 6.0 / 30.0).abs() < 1e-9);
    assert!((cursor_opacity_kfs[2].1 - 0.0).abs() < 1e-9);
    assert!((cursor_opacity_kfs[3].0 - 9.0 / 30.0).abs() < 1e-9);
    assert!((cursor_opacity_kfs[3].1 - 0.0).abs() < 1e-9);
    assert!((cursor_opacity_kfs[4].0 - 10.0 / 30.0).abs() < 1e-9);
    assert!((cursor_opacity_kfs[4].1 - 100.0).abs() < 1e-9);
    assert!((cursor_opacity_kfs[5].0 - 11.0 / 30.0).abs() < 1e-9);
    assert!((cursor_opacity_kfs[5].1 - 0.0).abs() < 1e-9);
}

#[test]
fn session_apply_drag_manifest_handles_missing_empty_and_coalesced_windows() {
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use psd_compositor::taxonomy_compositor_vo::LayerId;
    use psd_compositor::utility_effectcraft_runner::session_apply_drag_manifest;
    use psd_shared::EffectcraftTransportConfig;
    use serde_json::{Value, json};

    #[derive(Default)]
    struct RecordingDragSession {
        cursor_imports: usize,
        calls: Vec<(String, Value)>,
    }
    impl ICompositorEffectcraftSessionProtocol for RecordingDragSession {
        fn connect(&mut self, _: EffectcraftTransportConfig) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn exec(&mut self, command: &str, params: Value) -> Result<Value, CompositorDomainError> {
            self.calls.push((command.to_owned(), params));
            Ok(json!({"ok": true}))
        }
        fn batch(&mut self, _: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
            Ok(vec![])
        }
        fn info(&mut self) -> Result<Value, CompositorDomainError> {
            Ok(json!({}))
        }
        fn save(&mut self, _: &Path) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn close(&mut self) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn restore_layer_anchor(
            &mut self,
            _: u64,
            _: usize,
            _: u32,
        ) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn import_brush_overlay(&mut self) -> Result<LayerId, CompositorDomainError> {
            Ok(LayerId::new("1".to_owned()))
        }
        fn import_cursor_overlay(&mut self) -> Result<LayerId, CompositorDomainError> {
            self.cursor_imports += 1;
            Ok(LayerId::new("88".to_owned()))
        }
    }

    let dir = tempfile::tempdir().expect("tempdir");
    let mut layer_mapping = HashMap::new();
    layer_mapping.insert("layer_1".to_owned(), 3);
    layer_mapping.insert("layer_2".to_owned(), 4);

    // 1. Missing manifest file -> no-op.
    let mut session = RecordingDragSession::default();
    session_apply_drag_manifest(
        &mut session,
        &layer_mapping,
        &dir.path().join("does-not-exist.json"),
        30.0,
        (1.0, 0.0, 0.0),
        &std::collections::HashMap::new(),
    )
    .expect("missing manifest succeeds");
    assert_eq!(session.cursor_imports, 0);
    assert!(session.calls.is_empty());

    // 2. Empty drag_layers -> no-op.
    let manifest_path = dir.path().join("drag-manifest.json");
    std::fs::write(&manifest_path, json!({ "drag_layers": {} }).to_string()).unwrap();
    session_apply_drag_manifest(
        &mut session,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        &std::collections::HashMap::new(),
    )
    .expect("empty drag_layers succeeds");
    assert_eq!(session.cursor_imports, 0);

    // 3. Overlapping windows [2..6] and [4..9] coalesce into [2..9].
    std::fs::write(
        &manifest_path,
        json!({
            "drag_layers": {
                "layer_1": {
                    "name": "layer_1",
                    "animation_type": "drag",
                    "layer_id": "layer_1",
                    "keyframes": [
                        { "frame": 2, "opacity": 1.0, "scale": 0.0, "position": { "x": 1.0, "y": 1.0, "z": 0.0 } },
                        { "frame": 6, "opacity": 1.0, "scale": 0.0, "position": { "x": 2.0, "y": 2.0, "z": 0.0 } }
                    ]
                },
                "layer_2": {
                    "name": "layer_2",
                    "animation_type": "drag",
                    "layer_id": "layer_2",
                    "keyframes": [
                        { "frame": 4, "opacity": 1.0, "scale": 0.0, "position": { "x": 3.0, "y": 3.0, "z": 0.0 } },
                        { "frame": 9, "opacity": 1.0, "scale": 0.0, "position": { "x": 4.0, "y": 4.0, "z": 0.0 } }
                    ]
                }
            }
        })
        .to_string(),
    )
    .unwrap();
    session_apply_drag_manifest(
        &mut session,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        &std::collections::HashMap::new(),
    )
    .expect("overlapping windows");
    let opacity_kfs: Vec<(f64, f64)> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("layer").and_then(Value::as_u64) == Some(88)
                && p.get("path").and_then(Value::as_str) == Some("transform/opacity")
        })
        .map(|(_, p)| {
            (
                p.get("time").and_then(Value::as_f64).unwrap_or(-1.0),
                p.get("value").and_then(Value::as_f64).unwrap_or(-1.0),
            )
        })
        .collect();
    assert_eq!(opacity_kfs.len(), 4);
    assert!((opacity_kfs[0].0 - 1.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[0].1 - 0.0).abs() < 1e-9);
    assert!((opacity_kfs[1].0 - 2.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[1].1 - 100.0).abs() < 1e-9);
    assert!((opacity_kfs[2].0 - 9.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[2].1 - 100.0).abs() < 1e-9);
    assert!((opacity_kfs[3].0 - 10.0 / 30.0).abs() < 1e-9);
    assert!((opacity_kfs[3].1 - 0.0).abs() < 1e-9);
}

#[test]
fn session_apply_drag_manifest_validates_strictly_and_propagates_errors() {
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
    use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
    use psd_compositor::taxonomy_compositor_vo::LayerId;
    use psd_compositor::utility_effectcraft_runner::session_apply_drag_manifest;
    use psd_shared::EffectcraftTransportConfig;
    use serde_json::{Value, json};

    struct ConfigurableSession {
        cursor_imports: usize,
        cursor_id: Result<String, String>,
    }
    impl ICompositorEffectcraftSessionProtocol for ConfigurableSession {
        fn connect(&mut self, _: EffectcraftTransportConfig) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn exec(&mut self, _: &str, _: Value) -> Result<Value, CompositorDomainError> {
            Ok(json!({"ok": true}))
        }
        fn batch(&mut self, _: Vec<(String, Value)>) -> Result<Vec<Value>, CompositorDomainError> {
            Ok(vec![])
        }
        fn info(&mut self) -> Result<Value, CompositorDomainError> {
            Ok(json!({}))
        }
        fn save(&mut self, _: &Path) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn close(&mut self) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn restore_layer_anchor(
            &mut self,
            _: u64,
            _: usize,
            _: u32,
        ) -> Result<(), CompositorDomainError> {
            Ok(())
        }
        fn import_brush_overlay(&mut self) -> Result<LayerId, CompositorDomainError> {
            Ok(LayerId::new("1".to_owned()))
        }
        fn import_cursor_overlay(&mut self) -> Result<LayerId, CompositorDomainError> {
            self.cursor_imports += 1;
            match &self.cursor_id {
                Ok(id) => Ok(LayerId::new(id.clone())),
                Err(msg) => Err(CompositorDomainError::Validation(msg.clone())),
            }
        }
    }

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("drag-manifest.json");
    let mut layer_mapping = HashMap::new();
    layer_mapping.insert("layer_1".to_owned(), 3);

    // 1. Unknown layer_id on second entry fails before import_cursor_overlay is called.
    std::fs::write(
        &manifest_path,
        json!({
            "drag_layers": {
                "layer_1": { "name": "layer_1", "layer_id": "layer_1", "animation_type": "drag", "keyframes": [{ "frame": 1, "opacity": 1.0, "scale": 0.0, "position": { "x": 1.0, "y": 2.0, "z": 0.0 } }] },
                "unknown": { "name": "unknown", "layer_id": "unknown", "animation_type": "drag", "keyframes": [{ "frame": 2, "opacity": 1.0, "scale": 0.0, "position": { "x": 3.0, "y": 4.0, "z": 0.0 } }] }
            }
        })
        .to_string(),
    )
    .unwrap();
    let mut session = ConfigurableSession {
        cursor_imports: 0,
        cursor_id: Ok("88".to_owned()),
    };
    let err = session_apply_drag_manifest(
        &mut session,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        &std::collections::HashMap::new(),
    )
    .unwrap_err();
    assert!(err.to_string().contains("unknown layer id: unknown"));
    assert_eq!(session.cursor_imports, 0);

    // 2. Non-numeric keyframe coordinate fails strictly instead of defaulting to 0.
    std::fs::write(
        &manifest_path,
        json!({
            "drag_layers": {
                "layer_1": {
                    "name": "layer_1",
                    "animation_type": "drag",
                    "layer_id": "layer_1",
                    "keyframes": [{ "frame": 1, "opacity": 1.0, "scale": 0.0, "position": { "x": "bad", "y": 2.0, "z": 0.0 } }]
                }
            }
        })
        .to_string(),
    )
    .unwrap();
    let err = session_apply_drag_manifest(
        &mut session,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        &std::collections::HashMap::new(),
    )
    .unwrap_err();
    assert!(err.to_string().contains("Invalid drag manifest JSON"));
    assert_eq!(session.cursor_imports, 0);

    // 3. import_cursor_overlay failure propagates.
    std::fs::write(
        &manifest_path,
        json!({
            "drag_layers": {
                "layer_1": {
                    "name": "layer_1",
                    "animation_type": "drag",
                    "layer_id": "layer_1",
                    "keyframes": [{ "frame": 1, "opacity": 1.0, "scale": 0.0, "position": { "x": 1.0, "y": 2.0, "z": 0.0 } }]
                }
            }
        })
        .to_string(),
    )
    .unwrap();
    let mut failing_session = ConfigurableSession {
        cursor_imports: 0,
        cursor_id: Err("cursor import failed".to_owned()),
    };
    let err = session_apply_drag_manifest(
        &mut failing_session,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        &std::collections::HashMap::new(),
    )
    .unwrap_err();
    assert!(err.to_string().contains("cursor import failed"));

    // 4. Non-numeric LayerId fails to parse.
    let mut bad_id_session = ConfigurableSession {
        cursor_imports: 0,
        cursor_id: Ok("not-a-u32".to_owned()),
    };
    let err = session_apply_drag_manifest(
        &mut bad_id_session,
        &layer_mapping,
        &manifest_path,
        30.0,
        (1.0, 0.0, 0.0),
        &std::collections::HashMap::new(),
    )
    .unwrap_err();
    assert!(err.to_string().contains("invalid cursor layer id"));
}

#[test]
fn padded_capsule_covers_rectangular_and_square_corners_in_both_directions() {
    use psd_compositor::capabilities_compositor_mask_reveal::build_mask_reveal_plan;
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };
    for (width, height) in [(400.0_f64, 100.0_f64), (100.0, 400.0), (100.0, 100.0)] {
        let horizontal = width >= height;
        let axis = if horizontal {
            SweepAxis::Horizontal
        } else {
            SweepAxis::Vertical
        };
        let extent = if horizontal { width } else { height };
        let cross = if horizontal { height } else { width } * 1.2;
        for forward in [true, false] {
            let (first, last) = if forward {
                (0.0, extent)
            } else {
                (extent, 0.0)
            };
            let point = |frame, v| {
                if horizontal {
                    MotionKeyframeVO::new(frame, v, height / 2.0, 1.0)
                } else {
                    MotionKeyframeVO::new(frame, width / 2.0, v, 1.0)
                }
            };
            let config = RoundedRectRevealConfig {
                sweep_axis: axis,
                cross_axis_size: cross,
                position_x_anchor: if horizontal { first } else { width / 2.0 },
                position_y_anchor: if horizontal { height / 2.0 } else { first },
                ..Default::default()
            };
            let plan =
                build_mask_reveal_plan(&[point(0, first), point(30, last)], &[], &config).unwrap();
            let sweep_size = if horizontal {
                plan.static_size[0]
            } else {
                plan.static_size[1]
            };
            let pivot = if horizontal {
                plan.static_pos[0]
            } else {
                plan.static_pos[1]
            };
            // The straight central section of a capsule contains the full bounds,
            // including all corners, regardless of its roundness radius.
            let low = if forward { pivot } else { pivot - sweep_size };
            assert!(low + cross / 2.0 <= 0.0 + 1e-9);
            assert!(low + sweep_size - cross / 2.0 >= extent - 1e-9);
            assert!(cross >= if horizontal { height } else { width });
        }
    }
}

#[test]
fn emitted_rounded_reveal_cap_fits_inside_brush_in_all_directions_and_transports() {
    use psd_compositor::capabilities_compositor_effectcraft_session::EffectcraftSession;
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal as Reveal;
    use psd_compositor::contract_compositor_protocol::{
        ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSessionProtocol,
    };
    use psd_compositor::taxonomy_compositor_vo::{LayerTarget, MotionKeyframeVO};
    use psd_compositor::utility_effectcraft_runner::mask_reveal_config_for_layer;
    for horizontal in [true, false] {
        for forward in [true, false] {
            let (start, end) = if forward {
                (-60.0, 360.0)
            } else {
                (360.0, -60.0)
            };
            let point = |frame, v| {
                if horizontal {
                    MotionKeyframeVO::new(frame, v, 50.0, 1.0)
                } else {
                    MotionKeyframeVO::new(frame, 50.0, v, 1.0)
                }
            };
            let motion = [
                point(0, start),
                point(15, (start + end) / 2.0),
                point(30, end),
            ];
            let (width, height) = if horizontal {
                (300.0, 100.0)
            } else {
                (100.0, 300.0)
            };
            let layers = [serde_json::json!({"id": "layer_1", "bounds": {
                "x": 0.0, "y": 0.0, "width": width, "height": height
            }})];
            let fit = 2.0;
            let cfg =
                mask_reveal_config_for_layer("layer_1", &layers, &motion, 30.0, (fit, 0.0, 0.0));
            let mut commands = Vec::new();
            Reveal::apply_mask_reveal_with(
                LayerTarget::Id(12),
                &motion,
                &[],
                &cfg,
                |cmd, params| {
                    if cmd == "prop.addKey" {
                        commands.push(params);
                    }
                    Ok(serde_json::json!({"layer": 100}))
                },
            )
            .unwrap();
            let mut session = EffectcraftSession::with_fake_transport();
            Reveal::new()
                .apply_mask_reveal_session(&mut session, "12", &motion, &[], &cfg)
                .unwrap();
            let info = session.info().unwrap();
            let session_keys = info["keyframes"].as_array().unwrap();
            for keys in [&commands, session_keys] {
                let roundness = keys
                    .iter()
                    .find(|key| key["path"] == "contents/group/contents/rect/roundness")
                    .unwrap();
                assert_eq!(roundness["value"].as_f64(), Some(120.0));
            }
            for (i, brush) in [start, (start + end) / 2.0, end].into_iter().enumerate() {
                for keys in [&commands, session_keys] {
                    let size = &keys
                        .iter()
                        .filter(|v| v["path"] == "contents/group/contents/rect/size")
                        .nth(i)
                        .unwrap()["value"];
                    let pos = &keys
                        .iter()
                        .filter(|v| v["path"] == "transform/position")
                        .nth(i)
                        .unwrap()["value"];
                    let axis = usize::from(!horizontal);
                    let length = size[axis].as_f64().unwrap();
                    let width = size[1 - axis].as_f64().unwrap();
                    let center = pos[axis].as_f64().unwrap();
                    let sign = if forward { 1.0 } else { -1.0 };
                    let tip = center + sign * length / 2.0;
                    let trailing_edge = center - sign * length / 2.0;
                    assert!((sign * (tip - brush * fit) - 0.18 * width).abs() < 1e-8);
                    assert!((trailing_edge - (start * fit - sign * 0.82 * width)).abs() < 1e-8);
                    assert_eq!(width, 240.0);
                    if i == 2 {
                        let low = center - length / 2.0;
                        let high = center + length / 2.0;
                        assert!(low + width / 2.0 <= 0.0);
                        assert!(high - width / 2.0 >= 300.0 * fit);
                    }
                }
            }
        }
    }
}
