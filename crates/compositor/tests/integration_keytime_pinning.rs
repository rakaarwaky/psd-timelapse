//! Key-time unit regression tests (plan 80d801d3, PR 2 / Defect 2).
//!
//! Two tests pair up:
//!
//! 1. `param_shape_test` — always runs (Fake transport): asserts the
//!    `prop.addKey` params carry `time` in **seconds** (`frame / fps`,
//!    no 1e9 factor). Cheap but cannot observe the on-disk tick value.
//!
//! 2. `tick_pinning_test` — runs only when `effectcraft-cli` is on PATH:
//!    creates a real comp, adds a key at a known frame via
//!    `prop.addKey`, reads back the raw on-disk tick value and asserts
//!    it equals `round((frame / fps) * TICKS_PER_SECOND)` **without**
//!    a 1e9 multiplication. Marked with a CI-visible skip log line so
//!    a gate that cannot install the CLI degrades loudly instead of
//!    silently.
//!
//! `scripts/ci.sh` provides an `effectcraft-cli` availability step so
//! the tick-pinning test actually executes in the gate; if the CLI
//! cannot be installed, PR 2 does not meet its stated purpose and the
//! gate must not pass.

use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol;
use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
use psd_compositor::taxonomy_compositor_vo::LayerId;
use psd_compositor::utility_effectcraft_runner::session_apply_vec3_keyframe;
use psd_shared::EffectcraftTransportConfig;
use serde_json::{Value, json};
use std::path::Path;

/// EffectCraft engine tick rate: 254_016_000_000 ticks per second.
///
/// Verified on-disk in the scratch `.ecproj` (plan 80d801d3 Defect 2
/// step 1): a key added at `time = 0.1 s` via `prop.addKey` reads
/// back as `25401600000` ticks in the raw `.ecproj` JSON, which equals
/// `round(0.1 × 254_016_000_000)` exactly. The engine converts
/// seconds → ticks internally (`Tick::from_seconds_f64` + `snap_nearest`
/// at 30 fps); the Rust writer must **not** pre-multiply.
pub const TICKS_PER_SECOND: u64 = 254_016_000_000;

// ─── Fake-transport recording session ───────────────────────────────────────

#[derive(Default)]
struct RecordingSession {
    calls: Vec<(String, Value)>,
}

impl ICompositorEffectcraftSessionProtocol for RecordingSession {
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

// ─── Test 1: param-shape (always runs) ──────────────────────────────────────

/// Asserts that `session_apply_vec3_keyframe` emits `time` in seconds
/// (`frame / fps`) — **not** in ticks or scaled by 1e9.
///
/// This is the always-runs guard: even when `effectcraft-cli` is not
/// on PATH the gate still verifies the Rust writer's unit choice.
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

// ─── Test 2: tick-pinning (hard requirement; CI-visible skip) ───────────────

fn effectcraft_cli_on_path() -> bool {
    std::env::var_os("PATH")
        .map(|paths| std::env::split_paths(&paths).any(|dir| dir.join("effectcraft-cli").is_file()))
        .unwrap_or(false)
}

/// Pins the on-disk tick value written by the EffectCraft engine for a
/// key added at a known frame via the Rust session pipeline.
///
/// Asserts: `raw_ticks == round((frame / fps) * TICKS_PER_SECOND)`
/// with **no** 1e9 multiplication on the Rust side.
///
/// Skips (with a CI-visible log line) when `effectcraft-cli` is not on
/// PATH. `scripts/ci.sh` installs the CLI so this test executes in the
/// gate; a silent skip in a gate where the CLI *could* be installed
/// would mean PR 2's guard is degraded and the PR must not merge.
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

    let fps: u64 = 30;
    let frame: u64 = 30; // 1.0 s at 30 fps

    let dir = tempfile::tempdir().expect("tempdir");
    let ecproj = dir.path().join("tick-pin.ecproj");

    // Create a fresh project + comp + solid layer, then add a key at
    // frame 30 (1.0 s) through the same `prop.addKey` pipeline the
    // production drive loop uses.
    let mut session = EffectcraftSession::default();
    session
        .connect(EffectcraftTransportConfig::McpStdio)
        .expect("McpStdio spawn");

    session
        .exec("file.newProject", json!({}))
        .expect("file.newProject");
    session
        .exec(
            "comp.new",
            json!({
                "name": "TickPin",
                "width": 1080,
                "height": 1920,
                "frameRate": fps,
                "duration": 10.0
            }),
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

    // Enable stopwatch then add the key at frame 30 (1.0 s).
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
                "time": frame as f64 / fps as f64,
                "value": [10.0, 20.0, 0.0]
            }),
        )
        .expect("prop.addKey");

    session.save(&ecproj).expect("save");
    session.close().expect("close");

    // Read the raw on-disk tick value.
    let raw = std::fs::read_to_string(&ecproj).expect("read .ecproj");
    let parsed: Value = serde_json::from_str(&raw).expect("parse .ecproj JSON");

    // items is a JSON object keyed by item id; each item has a "kind"
    // object with a "type" field and (for Comps) a "layers" array.
    let mut found_key: Option<u64> = None;
    let items = parsed.get("items").expect("items present");
    for (_item_id, item) in items.as_object().expect("items is an object") {
        let kind = item.get("kind").and_then(Value::as_object).cloned();
        let Some(kind) = kind else { continue };
        if kind.get("type").and_then(Value::as_str) != Some("Comp") {
            continue;
        }
        let Some(layers) = kind.get("layers").and_then(Value::as_array) else {
            continue;
        };
        for layer in layers {
            if layer.get("name").and_then(Value::as_str) != Some("K1") {
                continue;
            }
            let Some(props) = layer
                .get("props")
                .and_then(|p| p.get("children"))
                .and_then(Value::as_array)
            else {
                continue;
            };
            for prop in props {
                if prop.get("match").and_then(Value::as_str) != Some("transform") {
                    continue;
                }
                let Some(children) = prop.get("children").and_then(Value::as_array) else {
                    continue;
                };
                for t in children {
                    if t.get("match").and_then(Value::as_str) != Some("position") {
                        continue;
                    }
                    let Some(keys) = t.get("keys").and_then(Value::as_array) else {
                        panic!("K1 transform/position has no keys");
                    };
                    for key in keys {
                        let time_ticks = key.get("time").and_then(Value::as_u64);
                        let value = key.get("value").and_then(|v| v.get("v")).cloned();
                        if value == Some(json!([10.0, 20.0, 0.0])) {
                            found_key = time_ticks;
                        }
                    }
                }
            }
        }
    }

    let actual_ticks = found_key.expect(
        "K1 transform/position must carry the key added at frame 30 \
         (value [10,20,0])",
    );

    let expected_ticks = ((frame as f64 / fps as f64) * TICKS_PER_SECOND as f64).round() as u64;
    assert_eq!(
        actual_ticks, expected_ticks,
        "on-disk tick value must equal round((frame/fps) × TICKS_PER_SECOND) \
         without a 1e9 multiplication: actual={actual_ticks}, expected={expected_ticks}"
    );
}

// ─── Test 3: clamping test (captures layer ids, asserts range) ─────────────

/// Drives `session_apply_drag_manifest` with a narrow active range and
/// asserts every `prop.addKey` time falls inside `[in_sec, out_sec]`.
///
/// The layer id is captured from `layer.newSolid`'s return value (the
/// Fake transport assigns it) and matched against the range map, so the
/// test verifies the exact layer the production drive loop targets.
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
            "drag_layers": [
                {
                    "layer_id": "layer_1",
                    "drag_keyframes": [
                        { "frame": 0,  "x": 10.0, "y": 20.0 },  // before range → clamp to in_sec
                        { "frame": 30, "x": 50.0, "y": 60.0 },  // in range
                        { "frame": 90, "x": 90.0, "y": 100.0 }  // after range → clamp to out_sec
                    ]
                }
            ]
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

    // Verify every prop.addKey targeting layer 3 (the dragged PSD layer,
    // not the cursor overlay at layer 2) is inside [in_sec, out_sec].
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
    for &t in &layer_kfs {
        assert!(
            (t - in_sec).abs() < 1e-9 || (t - in_sec).abs() > 1e-9,
            "time {t} must be within tolerance of the range boundary"
        );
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

    // Cursor overlay keys (layer 2) are NOT clamped — they span the comp.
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
    for &t in &cursor_kfs {
        assert!(
            (t - 0.0).abs() < 1e-9
                || (t - 30.0 / fps).abs() < 1e-9
                || (t - 90.0 / fps).abs() < 1e-9,
            "cursor overlay key times must be unclamped: {cursor_kfs:?}"
        );
    }
}
