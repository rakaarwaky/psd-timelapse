//! Unit tests for camera and brush manifest capabilities.

#[path = "fixture_recording_session.rs"]
pub mod recording_session;

use recording_session::RecordingSession;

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
    use psd_compositor::capabilities_compositor_effectcraft_brush_apply::plan_brush_keyframes;
    use psd_compositor::taxonomy_compositor_vo::{
        BrushKeyframeOp, BrushLayerManifest, MotionKeyframeVO,
    };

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
    use psd_compositor::capabilities_compositor_effectcraft_brush_apply::session_apply_brush_manifest;
    use psd_compositor::taxonomy_compositor_vo::{BrushLayerManifest, MotionKeyframeVO};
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
    use psd_compositor::capabilities_compositor_effectcraft_brush_apply::session_apply_brush_manifest;
    use psd_compositor::taxonomy_compositor_vo::{
        BrushKeyframeVO, BrushLayerManifest, MotionKeyframeVO,
    };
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
