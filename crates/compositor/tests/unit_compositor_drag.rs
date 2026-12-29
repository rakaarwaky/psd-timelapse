//! Unit tests for drag manifest application.

use std::collections::HashMap;
#[path = "fixture_recording_session.rs"]
pub mod recording_session;

use recording_session::RecordingSession;

#[test]
fn session_apply_drag_manifest_imports_cursor_and_animates_position_and_opacity() {
    use psd_compositor::capabilities_compositor_effectcraft_drag_apply::session_apply_drag_manifest;
    use serde_json::{Value, json};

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

    let mut session = RecordingSession::with_cursor_result(Ok("88".to_owned()));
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
    use psd_compositor::capabilities_compositor_effectcraft_drag_apply::session_apply_drag_manifest;
    use serde_json::{Value, json};

    let dir = tempfile::tempdir().expect("tempdir");
    let mut layer_mapping = HashMap::new();
    layer_mapping.insert("layer_1".to_owned(), 3);
    layer_mapping.insert("layer_2".to_owned(), 4);

    // 1. Missing manifest file -> no-op.
    let mut session = RecordingSession::with_cursor_result(Ok("88".to_owned()));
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
    use psd_compositor::capabilities_compositor_effectcraft_drag_apply::session_apply_drag_manifest;
    use serde_json::json;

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
    let mut session = RecordingSession::with_cursor_result(Ok("88".to_owned()));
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
    let mut failing_session =
        RecordingSession::with_cursor_result(Err("cursor import failed".to_owned()));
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
    let mut bad_id_session = RecordingSession::with_cursor_result(Ok("not-a-u32".to_owned()));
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
