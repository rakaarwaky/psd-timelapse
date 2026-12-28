//! EffectCraft runner utility for compositor capabilities.
//!
//! Layer-name/layer-id helpers and project-level session param builders used by
//! compositor capabilities. Keyframe param builders live in
//! `utility_effectcraft_params`, asset lookup in `utility_effectcraft_assets`,
//! mask-reveal geometry in `utility_effectcraft_mask_reveal`, and the drag/brush
//! session appliers in `capabilities_compositor_effectcraft_*_apply`.

use crate::taxonomy_compositor_constant::{COMP_FPS, COMP_HEIGHT_PX, COMP_WIDTH_PX};
use crate::taxonomy_compositor_error::CompositorDomainError;
use serde_json::{Value, json};
use std::path::Path;

// Re-export the shared keyframe helper type that moved to the taxonomy
// layer (AES301 split); `pub use` preserves the original public paths.
pub use crate::taxonomy_compositor_vo::EffectcraftKeyframes;

/// Execute effectcraft-cli with given arguments and return parsed JSON result.
///
/// # Arguments
/// * `ecproj_path` - Path to EffectCraft project file
/// * `args` - Command-line arguments to pass to `effectcraft-cli`
///
/// # Returns
/// * `Ok(serde_json::Value)` on success
/// * `Err(CompositorDomainError)` on failure
pub fn run_effectcraft(
    ecproj_path: &Path,
    args: &[&str],
) -> Result<serde_json::Value, CompositorDomainError> {
    let mut prefixed: Vec<&str> = Vec::with_capacity(4 + args.len());
    prefixed.push("--project");
    prefixed.push(ecproj_path.as_os_str().to_str().unwrap_or(""));
    if args.first().copied() == Some("exec") {
        prefixed.push("--save-as");
        prefixed.push(ecproj_path.as_os_str().to_str().unwrap_or(""));
    }
    prefixed.extend_from_slice(args);
    crate::utility_effectcraft_spawn::spawn_effectcraft_json(&prefixed)
}

/// Strip a trailing `/<file>.psd` or `\<file>.psd` (or `.psb`) suffix from an
/// imported EffectCraft layer name while preserving legitimate `/` in layer
/// names like `"BG / Sky"`.
#[must_use]
pub fn clean_imported_layer_name(name: &str) -> String {
    let trimmed = name.trim();
    if let Some((prefix, suffix)) = trimmed.rsplit_once(['/', '\\']) {
        let lower = suffix.trim().to_ascii_lowercase();
        if lower.ends_with(".psd") || lower.ends_with(".psb") {
            let cleaned = prefix.trim();
            if !cleaned.is_empty() {
                return cleaned.to_owned();
            }
        }
    }
    trimmed.to_owned()
}

/// Convert a PSD layer name to the manifest's canonical layer id.
///
/// Returns `None` when the cleaned name is not a generated `Layer N` name
/// (i.e. it is not a manifest-keyable layer).
pub fn layer_manifest_key(name: &str) -> Option<String> {
    let base = clean_imported_layer_name(name);
    let num = base.strip_prefix("Layer ")?;
    let num = num.parse::<usize>().ok()?;
    Some(format!("layer_{num}"))
}

/// Build the `comp.new` params JSON for a PSD timelapse composition.
pub fn session_comp_new_params(name: &str, fps: f64, duration_sec: f64) -> Value {
    let effective_fps = if fps.is_finite() && fps > 0.0 {
        fps
    } else {
        COMP_FPS
    };
    json!({
        "name": name,
        "width": COMP_WIDTH_PX,
        "height": COMP_HEIGHT_PX,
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

/// Parse a layer id from an EffectCraft `layer.addItem`/`layer.newCamera`
/// result. Supported shapes: `{"result": {"id": N}}` (MCP), `{"id": N}`
/// (MCP), `{"result": N}`, `{"layer": N}`, `{"result": {"layer": N}}`, and a
/// bare number. Returns `None` when no shape matches.
pub fn parse_effectcraft_layer_id(v: &Value) -> Option<u32> {
    v.get("result")
        .and_then(|r| r.get("id"))
        .and_then(|x| x.as_u64())
        .or_else(|| v.get("id").and_then(|x| x.as_u64()))
        .or_else(|| v.get("result").and_then(|x| x.as_u64()))
        .or_else(|| v.get("layer").and_then(|x| x.as_u64()))
        .or_else(|| {
            v.get("result")
                .and_then(|r| r.get("layer"))
                .and_then(|x| x.as_u64())
        })
        .or_else(|| v.as_u64())
        .map(|n| n as u32)
}

/// Match an imported PSD layer (`raw_name` / `layer_name`) to its
/// `manifest_layers` entry by name and record its canonical manifest `id`
/// in `layer_mapping`.
pub fn bind_manifest_layer_by_name(
    layer_mapping: &mut std::collections::HashMap<String, u32>,
    manifest_layers: &[serde_json::Value],
    raw_name: &str,
    layer_name: &str,
    layer_id: u32,
) {
    for manifest_layer in manifest_layers {
        let name_matches = manifest_layer
            .get("name")
            .and_then(|v| v.as_str())
            .is_some_and(|n| n == layer_name || n == raw_name);
        if name_matches
            && let Some(mid) = manifest_layer
                .get("id")
                .and_then(|v| v.as_str())
                .filter(|mid| !mid.is_empty())
        {
            layer_mapping.entry(mid.to_owned()).or_insert(layer_id);
        }
    }
}
