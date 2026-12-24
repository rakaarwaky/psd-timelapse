//! Utility for deriving brush cross-axis sizes from a scripting manifest.
//!
//! Extracted from `utility_effectcraft_runner.rs` to keep that file under the
//! AES301 FILE_TOO_LARGE gate (max 1000 lines). `utility_*` files must not
//! import from each other (AES201 FORBIDDEN_IMPORT), so this module is kept
//! self-contained and imports nothing from `utility_effectcraft_runner`.

use serde_json::Value;

/// Derive a per-layer cross-axis map (comp px) from manifest layer bounds and
/// the composition fit transform. Used by `plan_brush_keyframes` to make the
/// brush ring scale proportional to each design's size.
pub fn brush_cross_axes(
    manifest_layers: &[Value],
    fit_transform: (f64, f64, f64),
) -> std::collections::HashMap<String, f64> {
    let fit_scale = fit_transform.0;
    manifest_layers
        .iter()
        .filter_map(|l| {
            let id = l.get("id")?.as_str()?.to_owned();
            let b = l.get("bounds")?;
            let w = b.get("width")?.as_f64()?;
            let h = b.get("height")?.as_f64()?;
            let cross = (if w >= h { h } else { w }) * fit_scale * 1.2;
            Some((id, cross.max(20.0)))
        })
        .collect()
}
