//! Key-time unit regression tests (plan 80d801d3, PR 2 / Defect 2).
//!
//! Two tests pair up: a param-shape test that always runs (Fake transport,
//! asserts `prop.addKey` times carry seconds, not ticks), and a
//! tick-pinning test that runs only when `effectcraft-cli` is on PATH and
//! asserts the raw on-disk tick value equals
//! `round((frame / fps) * TICKS_PER_SECOND)`.
//!
//! Three clamping tests in this file drive `session_apply_drag_manifest` /
//! `session_apply_brush_manifest` with narrow and comp-duration-cap ranges.
//!
//! `RecordingSession` is the minimal fake (no camera/brush/failure
//! injection) to distinguish it from the richer variants in
//! `unit_compositor.rs`; it duplicates them because integration-test
//! crates cannot share test helpers.

use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
use psd_compositor::taxonomy_compositor_vo::LayerId;
use psd_compositor::utility_effectcraft_runner::session_apply_vec3_keyframe;
use psd_shared::EffectcraftTransportConfig;
use serde_json::{Value, json};
use std::path::Path;

/// EffectCraft engine tick rate (seconds → ticks conversion happens
/// engine-side; the writer must send seconds).
pub const TICKS_PER_SECOND: u64 = 254_016_000_000;

#[derive(Default)]
struct RecordingSession {
    calls: Vec<(String, Value)>,
}

impl ICompositorEffectcraftSessionProtocol for RecordingSession {
    fn is_fake(&self) -> bool {
        false
    }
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
        Ok(LayerId::new("2".to_owned()))
    }
}

/// Asserts that `session_apply_vec3_keyframe` emits `time` in seconds
/// (`frame / fps`) — **not** in ticks or scaled by 1e9.
#[test]
fn prop_addkey_param_shape_sends_seconds_not_ticks() {
    let fps: f64 = 30.0;
    let frame: u64 = 30; // 1.0 s at 30 fps

    let mut session = RecordingSession::default();
    session_apply_vec3_keyframe(
        &mut session,
        1,
        "transform/position",
        frame as f64 / fps,
        [10.0, 20.0, 0.0],
    )
    .expect("keyframe apply");

    let addkey_calls: Vec<&Value> = session
        .calls
        .iter()
        .filter(|(cmd, _)| cmd == "prop.addKey")
        .map(|(_, p)| p)
        .collect();
    assert_eq!(addkey_calls.len(), 1, "exactly one prop.addKey emitted");

    let time_val = addkey_calls[0]
        .get("time")
        .and_then(Value::as_f64)
        .expect("time field present");
    // frame 30 at 30 fps = 1.0 s — seconds, not ticks, not 1e9-scaled.
    assert!(
        (time_val - 1.0).abs() < 1e-9,
        "time must be 1.0 s (frame 30 / 30 fps), got {time_val}"
    );
    // Explicitly rule out the 1e9 factor: ticks would be 2.54016e11.
    assert!(
        time_val < 1e6,
        "time {time_val} is absurdly large — a 1e9 (or tick-scale) factor crept in"
    );
}

fn effectcraft_cli_on_path() -> bool {
    std::env::var_os("PATH")
        .map(|paths| std::env::split_paths(&paths).any(|dir| dir.join("effectcraft-cli").is_file()))
        .unwrap_or(false)
}

/// Pins the on-disk tick value written by the EffectCraft engine for a
/// key added at a known frame via the Rust session pipeline.
///
/// Asserts `raw_ticks == round((frame / fps) * TICKS_PER_SECOND)` with no
/// 1e9 multiplication. Skips with a CI-visible log line when
/// `effectcraft-cli` is not on PATH — the tick-pinning guard is degraded
/// and PR 2 must not merge without it.
#[test]
fn prop_addkey_tick_value_on_disk_matches_seconds_conversion() {
    if !effectcraft_cli_on_path() {
        eprintln!(
            "SKIPPED (CI-VISIBLE): prop_addkey_tick_value_on_disk_matches_seconds_conversion \
             — effectcraft-cli not on PATH; scripts/ci.sh must install it for this \
             test to execute. The tick-pinning guard is degraded; PR 2 must not \
             merge without it."
        );
        return;
    }

    use psd_compositor::capabilities_compositor_effectcraft_session::EffectcraftSession;

    let fps = 29.97;
    let frame: u64 = 30;

    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj = dir.path().join("tick-pin.ecproj");

    let mut session = EffectcraftSession::default();
    session
        .connect(EffectcraftTransportConfig::McpStdio)
        .expect("McpStdio spawn");

    session
        .exec("file.newProject", json!({}))
        .expect("file.newProject");
    // 10.0 s chosen for brevity; the key at 1.0 s is well within range regardless.
    session
        .exec(
            "comp.new",
            psd_compositor::utility_effectcraft_runner::session_comp_new_params(
                "TickPin", fps, 10.0,
            ),
        )
        .expect("comp.new");
    session
        .exec("comp.open", json!({ "comp": 1 }))
        .expect("comp.open");
    let layer_res = session
        .exec("layer.newSolid", json!({ "name": "K1" }))
        .expect("layer.newSolid");
    let layer_id =
        psd_compositor::utility_effectcraft_runner::parse_effectcraft_layer_id(&layer_res)
            .expect("layer id parsed");

    session
        .exec(
            "prop.toggleAnimation",
            json!({ "layer": layer_id, "path": "transform/position" }),
        )
        .expect("toggleAnimation");
    session
        .exec(
            "prop.addKey",
            json!({
                "layer": layer_id,
                "path": "transform/position",
                "time": frame as f64 / fps,
                "value": [10.0, 20.0, 0.0]
            }),
        )
        .expect("prop.addKey");

    session.save(&ecproj).expect("save");
    session.close().expect("close");

    // Read the raw on-disk tick value.
    let raw = std::fs::read_to_string(&ecproj).expect("read .ecproj");
    let parsed: Value = serde_json::from_str(&raw).expect("parse .ecproj JSON");

    let found_key = match find_key_ticks(&parsed, "K1", json!([10.0, 20.0, 0.0])) {
        Some(ticks) => ticks,
        None => panic!(
            "no key with value [10,20,0] on K1 — on-disk schema may have drifted \
             (item lacking kind/layers, container rename) or the key was not written"
        ),
    };

    let comp = &parsed["items"]["1"]["kind"];
    assert_eq!(comp["frame_rate"], json!({"num": 30000, "den": 1001}));
    let expected_ticks = frame * TICKS_PER_SECOND * 1001 / 30000;
    assert_eq!(
        found_key, expected_ticks,
        "on-disk tick value must equal round((frame/fps) × TICKS_PER_SECOND) \
         without a 1e9 multiplication: actual={found_key}, expected={expected_ticks}"
    );
}

/// Walks the on-disk `.ecproj` schema to find the tick value of a
/// `transform/position` key carrying `expected_value` on a layer named
/// `layer_name`. Returns `None` when the schema shape has drifted
/// (container rename, missing keys array, …) so callers can fail with
/// a message naming the drift instead of a bare panic.
fn find_key_ticks(doc: &Value, layer_name: &str, expected_value: Value) -> Option<u64> {
    // items is a JSON object keyed by item id; each item has a "kind"
    // object with a "type" field and (for Comps) a "layers" array.
    let items = doc.get("items")?;
    let items = items.as_object()?;
    for item in items.values() {
        let Some(kind) = item.get("kind").and_then(Value::as_object) else {
            continue;
        };
        if kind.get("type").and_then(Value::as_str) != Some("Comp") {
            continue;
        }
        let Some(layers) = kind.get("layers").and_then(Value::as_array) else {
            continue;
        };
        for layer in layers {
            if layer.get("name").and_then(Value::as_str) != Some(layer_name) {
                continue;
            }
            let props = layer.get("props")?.get("children")?.as_array()?;
            for prop in props {
                if prop.get("match").and_then(Value::as_str) != Some("transform") {
                    continue;
                }
                let children = prop.get("children")?.as_array()?;
                for t in children {
                    if t.get("match").and_then(Value::as_str) != Some("position") {
                        continue;
                    }
                    let Some(keys) = t.get("keys").and_then(Value::as_array) else {
                        continue;
                    };
                    for key in keys {
                        let value = key.get("value").and_then(|v| v.get("v")).cloned();
                        if value == Some(expected_value.clone()) {
                            // Tolerate an integer or float JSON repr for the tick value;
                            // genuine drift (missing `time` / `v` field) yields None.
                            return key.get("time").and_then(|t| {
                                t.as_u64().or_else(|| t.as_f64().map(|f| f.round() as u64))
                            });
                        }
                    }
                }
            }
        }
    }
    None
}

/// Drives `session_apply_drag_manifest` with a narrow active range and
/// asserts every `prop.addKey` time falls inside `[in_sec, out_sec]`.
#[test]
fn drag_manifest_key_times_clamped_to_layer_active_range() {
    use psd_compositor::utility_effectcraft_runner::session_apply_drag_manifest;

    let fps: f64 = 30.0;
    // Layer active range: frames 30–60 → 1.0 s to 2.0 s at 30 fps.
    let in_sec = 30.0 / fps;
    let out_sec = 60.0 / fps;

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("drag-manifest.json");
    std::fs::write(
        &manifest_path,
        json!({
            "drag_layers": {
                "layer_1": {
                    "name": "layer_1",
                    "layer_id": "layer_1",
                    "animation_type": "drag",
                    "keyframes": [
                        { "frame": 0,  "opacity": 1.0, "scale": 0.0, "position": { "x": 10.0, "y": 20.0, "z": 0.0 } },
                        { "frame": 30, "opacity": 1.0, "scale": 0.0, "position": { "x": 50.0, "y": 60.0, "z": 0.0 } },
                        { "frame": 90, "opacity": 1.0, "scale": 0.0, "position": { "x": 90.0, "y": 100.0, "z": 0.0 } }
                    ]
                }
            }
        })
        .to_string(),
    )
    .expect("write manifest");

    // layer_1 → EC layer id 3 (deterministic Fake transport).
    let mut layer_mapping = std::collections::HashMap::new();
    layer_mapping.insert("layer_1".to_owned(), 3_u32);

    let ranges: std::collections::HashMap<String, (f64, f64)> =
        std::collections::HashMap::from([("layer_1".to_owned(), (in_sec, out_sec))]);

    let mut session = RecordingSession::default();
    session_apply_drag_manifest(
        &mut session,
        &layer_mapping,
        &manifest_path,
        fps,
        (1.0, 0.0, 0.0),
        &ranges,
    )
    .expect("session_apply_drag_manifest");

    let layer_kfs: Vec<f64> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("layer").and_then(Value::as_u64) == Some(3)
                && p.get("path").and_then(Value::as_str) == Some("transform/position")
        })
        .map(|(_, p)| p.get("time").and_then(Value::as_f64).expect("time present"))
        .collect();

    assert_eq!(
        layer_kfs.len(),
        3,
        "three drag keyframes recorded for layer 3"
    );
    // The per-key boundary checks above are subsumed by the three exact
    // clamped-value asserts that follow; the loop stays as a guard against
    // a future 4th key escaping the range.
    for &t in &layer_kfs {
        assert!(
            t >= in_sec - 1e-9 && t <= out_sec + 1e-9,
            "key time {t} s outside layer active range [{in_sec}, {out_sec}]"
        );
    }
    // Frame 0 → 0.0 s clamped to in_sec = 1.0 s.
    assert!(
        (layer_kfs[0] - in_sec).abs() < 1e-9,
        "frame 0 clamped to in_sec: {layer_kfs:?}"
    );
    // Frame 30 → 1.0 s, in range, unchanged.
    assert!(
        (layer_kfs[1] - 30.0 / fps).abs() < 1e-9,
        "frame 30 unchanged: {layer_kfs:?}"
    );
    // Frame 90 → 3.0 s clamped to out_sec = 2.0 s.
    assert!(
        (layer_kfs[2] - out_sec).abs() < 1e-9,
        "frame 90 clamped to out_sec: {layer_kfs:?}"
    );

    // The cursor follows the same position timeline as the dragged layer.
    let cursor_kfs: Vec<f64> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("layer").and_then(Value::as_u64) == Some(2)
                && p.get("path").and_then(Value::as_str) == Some("transform/position")
        })
        .map(|(_, p)| p.get("time").and_then(Value::as_f64).expect("time present"))
        .collect();
    assert_eq!(
        cursor_kfs, layer_kfs,
        "cursor and dragged layer share key times"
    );
}

/// Pins the comp-duration-cap behavior: when the active range's upper
/// bound is the comp duration (not a narrow window), a key inside the
/// range is **not** clamped — the clamp is identity for in-range keys
/// regardless of how wide the range is.
#[test]
fn drag_manifest_key_times_identity_when_in_range_under_comp_duration_cap() {
    use psd_compositor::utility_effectcraft_runner::session_apply_drag_manifest;

    let fps: f64 = 30.0;
    // Comp-duration cap: the range spans the whole comp (10.7 s), so the
    // frame-90 key (3.0 s) is in range and must pass through unchanged.
    let in_sec = 0.0;
    let out_sec = 10.7;

    let dir = tempfile::tempdir().expect("tempdir");
    let manifest_path = dir.path().join("drag-manifest.json");
    std::fs::write(
        &manifest_path,
        json!({
            "drag_layers": {
                "layer_1": {
                    "name": "layer_1",
                    "layer_id": "layer_1",
                    "animation_type": "drag",
                    "keyframes": [
                        { "frame": 90, "opacity": 1.0, "scale": 0.0, "position": { "x": 50.0, "y": 60.0, "z": 0.0 } }
                    ]
                }
            }
        })
        .to_string(),
    )
    .expect("write manifest");

    let mut layer_mapping = std::collections::HashMap::new();
    layer_mapping.insert("layer_1".to_owned(), 3_u32);

    let ranges: std::collections::HashMap<String, (f64, f64)> =
        std::collections::HashMap::from([("layer_1".to_owned(), (in_sec, out_sec))]);

    let mut session = RecordingSession::default();
    session_apply_drag_manifest(
        &mut session,
        &layer_mapping,
        &manifest_path,
        fps,
        (1.0, 0.0, 0.0),
        &ranges,
    )
    .expect("session_apply_drag_manifest");

    let layer_kfs: Vec<f64> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("layer").and_then(Value::as_u64) == Some(3)
                && p.get("path").and_then(Value::as_str) == Some("transform/position")
        })
        .map(|(_, p)| p.get("time").and_then(Value::as_f64).expect("time present"))
        .collect();
    assert_eq!(layer_kfs.len(), 1, "one drag keyframe recorded for layer 3");
    // 3.0 s is in [0.0, 10.7], so the key must be unchanged.
    assert!(
        (layer_kfs[0] - 90.0 / fps).abs() < 1e-9,
        "in-range key under the comp-duration cap must be unchanged: {layer_kfs:?}"
    );
}

/// Drives `session_apply_brush_manifest` with a narrow active range and
/// asserts every emitted `prop.addKey` time falls inside `[in_sec, out_sec]`.
#[test]
fn brush_manifest_key_times_clamped_to_layer_active_range() {
    use psd_compositor::taxonomy_compositor_vo::{
        BrushKeyframeVO, BrushLayerManifest, MotionKeyframeVO,
    };
    use psd_compositor::utility_effectcraft_runner::session_apply_brush_manifest;

    let fps: f64 = 30.0;
    // Layer active range: frames 30–60 → 1.0 s to 2.0 s at 30 fps.
    let in_sec = 30.0 / fps;
    let out_sec = 60.0 / fps;

    let layers = vec![BrushLayerManifest {
        brush_stroke: None,
        layer_id: "layer_1".to_owned(),
        motion_keyframes: vec![
            MotionKeyframeVO::new(0, 10.0, 20.0, 0.5), // before range → clamps to frame 30
            MotionKeyframeVO::new(30, 50.0, 60.0, 1.0), // in range
        ],
        brush_keyframes: vec![
            BrushKeyframeVO::new(90, 0.5, 50.0, 1.0), // after range → clamps to frame 60
        ],
    }];

    let ranges: std::collections::HashMap<String, (f64, f64)> =
        std::collections::HashMap::from([("layer_1".to_owned(), (in_sec, out_sec))]);

    let mut session = RecordingSession::default();
    session_apply_brush_manifest(
        &mut session,
        &layers,
        fps,
        (1.0, 0.0, 0.0),
        &std::collections::HashMap::new(),
        &ranges,
    )
    .expect("session_apply_brush_manifest");

    let brush_kfs: Vec<f64> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("layer").and_then(Value::as_u64) == Some(1)
                && p.get("path").and_then(Value::as_str) != Some("transform/opacity")
        })
        .map(|(_, p)| p.get("time").and_then(Value::as_f64).expect("time present"))
        .collect();
    assert!(!brush_kfs.is_empty(), "expected brush overlay keyframes");
    for &t in &brush_kfs {
        assert!(
            t >= in_sec - 1e-9 && t <= out_sec + 1e-9,
            "brush key time {t} s outside layer active range [{in_sec}, {out_sec}]"
        );
    }

    // Opacity keys: hide-window frames [0, in_f - 1, out_f + 1] plus the
    // clamped brush-key opacity at out_sec (bk.opacity 1.0 → 100.0).
    let opacity_kfs: Vec<f64> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("layer").and_then(Value::as_u64) == Some(1)
                && p.get("path").and_then(Value::as_str) == Some("transform/opacity")
        })
        .map(|(_, p)| p.get("time").and_then(Value::as_f64).expect("time present"))
        .collect();
    let in_f = (in_sec * fps).round() as i64;
    let out_f = (out_sec * fps).round() as i64;
    for &t in &opacity_kfs {
        assert!(
            (t - 0.0).abs() < 1e-9
                || (t - (in_f - 1) as f64 / fps).abs() < 1e-9
                || (t - (out_f + 1) as f64 / fps).abs() < 1e-9
                || (t - out_sec).abs() < 1e-9,
            "opacity key time {t} s outside the clamped hide window \
             [0, {in_f}..={out_f}] (in_f={in_f}, out_f={out_f})"
        );
    }
    // Exact clamped opacity bound: when brush keyframes exist, the motion
    // keyframes contribute no opacity keys of their own (the code skips
    // mk.opacity in that case), so the only non-zero opacity value is the
    // bk key's, clamped from frame 90 to out_sec. Assert it carries 100.0
    // (bk 90's opacity 1.0) — proving the clamped time out_sec, not the
    // unclamped frame-90 → 3.0 s value.
    let opacity_at = |t: f64| -> f64 {
        session
            .calls
            .iter()
            .find(|(cmd, p)| {
                cmd == "prop.addKey"
                    && p.get("layer").and_then(Value::as_u64) == Some(1)
                    && p.get("path").and_then(Value::as_str) == Some("transform/opacity")
                    && p.get("time")
                        .and_then(Value::as_f64)
                        .is_some_and(|x| (x - t).abs() < 1e-12)
            })
            .and_then(|(_, p)| p.get("value"))
            .and_then(Value::as_f64)
            .unwrap_or(f64::NAN)
    };
    let v_out = opacity_at(out_sec);
    assert!(
        (v_out - 100.0).abs() < 1e-9,
        "brush-key opacity clamped to out_sec must carry 100.0 (bk 90's opacity 1.0): {v_out}"
    );
}

/// Pins the `plan_brush_keyframes` ordering assumption: scale-key endpoints
/// follow input order (`first()`/`last()` of each keyframe vec), not
/// `min()`/`max()` — verified with out-of-ascending-order motion keyframes.
#[test]
fn brush_scale_key_endpoints_follow_input_order_not_min_max() {
    use psd_compositor::taxonomy_compositor_vo::{BrushLayerManifest, MotionKeyframeVO};
    use psd_compositor::utility_effectcraft_runner::session_apply_brush_manifest;

    let fps: f64 = 30.0;
    let layers = vec![BrushLayerManifest {
        brush_stroke: None,
        layer_id: "layer_1".to_owned(),
        // Out-of-ascending-order motion keyframes: frames [30, 0].
        motion_keyframes: vec![
            MotionKeyframeVO::new(30, 50.0, 60.0, 1.0),
            MotionKeyframeVO::new(0, 10.0, 20.0, 0.5),
        ],
        brush_keyframes: vec![],
    }];

    let mut session = RecordingSession::default();
    session_apply_brush_manifest(
        &mut session,
        &layers,
        fps,
        (1.0, 0.0, 0.0),
        &std::collections::HashMap::new(),
        &std::collections::HashMap::new(),
    )
    .expect("session_apply_brush_manifest");

    let scale_kfs: Vec<f64> = session
        .calls
        .iter()
        .filter(|(cmd, p)| {
            cmd == "prop.addKey"
                && p.get("layer").and_then(Value::as_u64) == Some(1)
                && p.get("path").and_then(Value::as_str) == Some("transform/scale")
        })
        .map(|(_, p)| p.get("time").and_then(Value::as_f64).expect("time present"))
        .collect();
    // first() = frame 30 (1.0 s) and last() = frame 0 (0.0 s) in input order,
    // NOT min()=0 (0.0 s) and max()=30 (1.0 s) — same set, different order.
    assert_eq!(
        scale_kfs,
        vec![30.0 / fps, 0.0],
        "scale key endpoints must follow input order (first frame 30, then frame 0): {scale_kfs:?}"
    );
}
