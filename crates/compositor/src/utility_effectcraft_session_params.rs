//! EffectCraft session parameter builders.
//!
//! Stateless JSON param payloads for the persistent-session `comp.new` and
//! `layer.timing` commands.

use serde_json::{Value, json};

/// Build the `comp.new` params JSON for a PSD timelapse composition.
pub fn session_comp_new_params(name: &str, fps: f64, duration_sec: f64) -> Value {
    let effective_fps = if fps > 0.0 { (fps as u32).max(1) } else { 30 };
    json!({
        "name": name,
        "width": 1080,
        "height": 1920,
        "duration": duration_sec,
        "frameRate": effective_fps,
        "background": [0, 0, 0],
    })
}

/// Build a `layer.timing` params JSON.
pub fn session_timing_params(
    layer_id: u32,
    start_sec: f64,
    end_sec: f64,
    duration_sec: f64,
) -> Value {
    json!({
        "layers": [layer_id],
        "in": start_sec,
        "out": end_sec.min(duration_sec),
        "start": 0.0,
    })
}
