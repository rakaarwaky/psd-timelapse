//! EffectCraft runner utility for compositor capabilities.
//!
//! Layer-name/layer-id helpers and project-level session param builders used by
//! compositor capabilities. Keyframe param builders live in
//! `utility_effectcraft_params`, asset lookup in `utility_effectcraft_assets`,
//! mask-reveal geometry in `utility_effectcraft_mask_reveal`, and the drag/brush
//! session appliers in `capabilities_compositor_effectcraft_*_apply`.

use crate::taxonomy_compositor_constant::{COMP_FPS, COMP_HEIGHT_PX, COMP_WIDTH_PX};
use serde_json::{Value, json};

// Re-export the shared keyframe helper type that moved to the taxonomy
// layer (AES301 split); `pub use` preserves the original public paths.
pub use crate::taxonomy_compositor_vo::EffectcraftKeyframes;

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
///
/// `occurrence` disambiguate duplicate display names: it selects the
/// `occurrence`-th manifest entry (in manifest order) whose name matches, so
/// the k-th imported layer of a repeated name binds to the k-th same-named
/// manifest entry instead of every duplicate collapsing onto the first
/// (SA-S2-001). For unique names pass `0`.
///
/// Numbered display names (e.g. `"vm 2"`) fall back to their base name
/// (`"vm"`) when no manifest entry matches the full name, preferring the
/// first manifest entry not yet bound.
pub fn bind_manifest_layer_by_name(
    layer_mapping: &mut std::collections::HashMap<String, u32>,
    manifest_layers: &[psd_scripting::taxonomy_scripting_vo::LayerManifest],
    raw_name: &str,
    layer_name: &str,
    layer_id: u32,
    occurrence: usize,
) {
    // Exact name matches first: the occurrence-th (in manifest order) wins.
    let mut seen = 0usize;
    for manifest_layer in manifest_layers {
        let name_matches = manifest_layer.name == layer_name || manifest_layer.name == raw_name;
        if name_matches && !manifest_layer.id.is_empty() {
            if seen == occurrence {
                layer_mapping
                    .entry(manifest_layer.id.clone())
                    .or_insert(layer_id);
                return;
            }
            seen += 1;
        }
    }

    // Fallback for numbered display names with no exact match: bind via
    // the base name, preferring the first manifest entry not yet bound.
    let base_name = layer_name
        .rsplit_once(' ')
        .filter(|(_, suffix)| suffix.parse::<usize>().is_ok_and(|n| n >= 2))
        .map(|(base, _)| base);
    if let Some(layer) = base_name.and_then(|base| {
        manifest_layers.iter().find(|layer| {
            !layer.id.is_empty() && !layer_mapping.contains_key(&layer.id) && layer.name == base
        })
    }) {
        layer_mapping.insert(layer.id.clone(), layer_id);
    }
}
