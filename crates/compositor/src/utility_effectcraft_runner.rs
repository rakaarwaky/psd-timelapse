//! EffectCraft runner utility for compositor capabilities.
//!
//! Stateless helper function for invoking `effectcraft-cli` from compositor capabilities.
//! All capabilities use this to avoid duplicate `run_effectcraft` implementations.

use crate::taxonomy_compositor_constant::{
    BRUSH_ASSET_SIZE_PX, BRUSH_REVEAL_CAP_LAG_RATIO, COMP_FPS, COMP_HEIGHT_PX, COMP_WIDTH_PX,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{BrushKeyframeOp, BrushLayerManifest};
use psd_shared::taxonomy_common_constant::{BRUSH_MATTE_CROSS_SCALE, BRUSH_RING_CROSS_SCALE};
use psd_shared::taxonomy_effectcraft_names::brush_reveal_shape_name;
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
    let mut cmd = std::process::Command::new("effectcraft-cli");
    cmd.arg("--project").arg(ecproj_path);
    cmd.args(args);
    if args.first().copied() == Some("exec") {
        cmd.arg("--save-as").arg(ecproj_path);
    }
    let output = cmd
        .stdout(std::process::Stdio::piped())
        .stderr(std::process::Stdio::piped())
        .output()
        .map_err(|e| {
            if e.kind() == std::io::ErrorKind::NotFound {
                CompositorDomainError::Io(
                    "effectcraft-cli not found on PATH; install EffectCraft CLI or add it to PATH"
                        .to_owned(),
                )
            } else {
                CompositorDomainError::Validation(format!("Failed to spawn effectcraft-cli: {e}"))
            }
        })?;
    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        let cmd_label = args.iter().take(2).copied().collect::<Vec<_>>().join(" ");
        return Err(CompositorDomainError::Validation(format!(
            "effectcraft-cli ({cmd_label}) failed: {stderr}"
        )));
    }
    let stdout = String::from_utf8_lossy(&output.stdout);
    let trimmed = stdout.trim();
    if trimmed.is_empty() {
        return Ok(serde_json::Value::Null);
    }
    serde_json::from_str(trimmed).map_err(|e| {
        CompositorDomainError::Validation(format!(
            "Failed to parse effectcraft-cli JSON output: {e}; stdout: {trimmed}"
        ))
    })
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

/// Locate a shared asset file in `crates/shared/assets`.
///
/// Searches CWD-relative repo paths, the executable's directory tree, and the
/// build-tree `CARGO_MANIFEST_DIR` fallback; returns the canonicalized path
/// of the first existing candidate.
fn locate_shared_asset(file_name: &str) -> Result<std::path::PathBuf, CompositorDomainError> {
    let mut candidates: Vec<std::path::PathBuf> = [
        format!("crates/shared/assets/{file_name}"),
        format!("../../shared/assets/{file_name}"),
        format!("../shared/assets/{file_name}"),
        format!("./crates/shared/assets/{file_name}"),
    ]
    .into_iter()
    .map(std::path::PathBuf::from)
    .collect();
    if let Ok(exe) = std::env::current_exe()
        && let Some(dir) = exe.parent()
    {
        candidates.push(dir.join("crates/shared/assets").join(file_name));
        candidates.push(dir.join("assets").join(file_name));
    }
    candidates.push(
        std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../shared/assets")
            .join(file_name),
    );

    for candidate in &candidates {
        if candidate.exists() {
            return candidate
                .canonicalize()
                .map_err(|e| CompositorDomainError::Io(e.to_string()));
        }
    }

    let searched = candidates
        .iter()
        .map(|p| p.display().to_string())
        .collect::<Vec<_>>()
        .join(", ");
    Err(CompositorDomainError::Validation(format!(
        "{file_name} not found in shared assets (searched: {searched}; place {file_name} in <exe_dir>/assets/{file_name} or crates/shared/assets/{file_name})"
    )))
}

/// Locate `brush.png` in shared assets.
pub fn locate_brush_asset() -> Result<std::path::PathBuf, CompositorDomainError> {
    locate_shared_asset("brush.png")
}

/// Locate `cursor.png` in shared assets.
pub fn locate_cursor_asset() -> Result<std::path::PathBuf, CompositorDomainError> {
    locate_shared_asset("cursor.png")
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

/// Build a 3D keyframe param payload.
pub fn keyframe_vec3_params(layer: u32, prop_path: &str, time: f64, value: [f64; 3]) -> Value {
    json!({
        "layer": layer,
        "path": prop_path,
        "time": time,
        "value": [value[0], value[1], value[2]],
    })
}

/// Disable spatial auto-tangents, which can curve a position even with linear timing.
pub(crate) fn linear_position_keys(layer: u32, times: impl IntoIterator<Item = f64>) -> Value {
    let keys: Vec<_> = times
        .into_iter()
        .map(|time| json!({"layer": layer, "path": "transform/position", "time": time}))
        .collect();
    json!({"spatial": "linear", "keys": keys})
}

/// Apply one animated vec3 keyframe.
pub fn session_apply_vec3_keyframe(
    session: &mut dyn crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol,
    layer: u32,
    prop_path: &str,
    time: f64,
    value: [f64; 3],
) -> Result<(), CompositorDomainError> {
    let params = keyframe_vec3_params(layer, prop_path, time, value);
    session.exec("prop.addKey", params)?;
    Ok(())
}

/// Apply one animated scalar keyframe.
pub fn session_apply_scalar_keyframe(
    session: &mut dyn crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol,
    layer: u32,
    prop_path: &str,
    time: f64,
    value: f64,
) -> Result<(), CompositorDomainError> {
    let params = keyframe_scalar_params(layer, prop_path, time, value);
    session.exec("prop.addKey", params)?;
    Ok(())
}

/// Build a scalar keyframe param payload.
pub fn keyframe_scalar_params(layer: u32, prop_path: &str, time: f64, value: f64) -> Value {
    json!({"layer": layer, "path": prop_path, "time": time, "value": value})
}

/// Convert a scripting-manifest blend mode string (snake_case, e.g. `color_burn`)
/// to the EffectCraft `layer.setBlendMode` mode name (PascalCase, e.g. `ColorBurn`).
///
/// Unknown/empty values map to `Normal` so a malformed manifest cannot break the
/// session drive; the PSD's real blend was already parsed by scripting.
#[must_use]
pub fn effectcraft_blend_mode_name(manifest_blend_mode: &str) -> String {
    let trimmed = manifest_blend_mode.trim();
    if trimmed.is_empty() {
        return "Normal".to_owned();
    }
    trimmed
        .split('_')
        .filter(|part| !part.is_empty())
        .map(|part| {
            let mut chars = part.chars();
            match chars.next() {
                Some(first) => {
                    let mut s = first.to_uppercase().collect::<String>();
                    s.push_str(&chars.as_str().to_ascii_lowercase());
                    s
                }
                None => String::new(),
            }
        })
        .collect()
}

/// Clamps `time` into `[in_sec, out_sec]`. If the range is inverted
/// (`in_sec >= out_sec`) or either bound is non-finite, returns `time`
/// unchanged — a bad range never hides every key. The degenerate case logs
/// one warning per layer (caller passes `Some(layer_id)`), not per key.
pub fn clamp_key_time(time: f64, in_sec: f64, out_sec: f64, layer_id: Option<&str>) -> f64 {
    if in_sec < out_sec {
        time.clamp(in_sec, out_sec)
    } else {
        // Degenerate (inverted or non-finite) range: keep the key so a bad
        // range never silently disables clamping for every key.
        tracing::warn!(
            ?layer_id,
            "inverted or non-finite key-time range [{in_sec}, {out_sec}]; keys left unclamped"
        );
        time
    }
}

/// Apply the drag-manifest keyframes to a persistent session: animate each
/// dragged PSD layer's `transform/position`, import `cursor.png` once when any
/// drag entry has keyframes, and keyframe the cursor overlay's
/// `transform/position` and `transform/opacity` across coalesced drag windows.
pub fn session_apply_drag_manifest(
    session: &mut dyn crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol,
    layer_mapping: &std::collections::HashMap<String, u32>,
    drag_manifest_path: &Path,
    fps_f64: f64,
    fit_transform: (f64, f64, f64),
    layer_active_ranges: &std::collections::HashMap<String, (f64, f64)>,
) -> Result<(), CompositorDomainError> {
    if !drag_manifest_path.is_file() {
        return Ok(());
    }
    let (fit_scale, offset_x, offset_y) = fit_transform;
    let drag_layers = EffectcraftKeyframes::parse_drag_manifest_layers(drag_manifest_path)?;

    // Per-layer active range `[in_sec, out_sec]` (layer time), the same values the
    // `layer.timing` call uses; keys outside the range are clamped to stay in-span.
    let mut clamp_times = Vec::with_capacity(drag_layers.len());
    let mut resolved_targets = Vec::with_capacity(drag_layers.len());
    for entry in drag_layers {
        let Some(ec_layer) = layer_mapping.get(&entry.layer_id) else {
            return Err(CompositorDomainError::Validation(format!(
                "drag manifest references unknown layer id: {}",
                entry.layer_id
            )));
        };
        let range = layer_active_ranges
            .get(&entry.layer_id)
            .copied()
            .unwrap_or((0.0, f64::INFINITY));
        clamp_times.push(range);
        resolved_targets.push((*ec_layer, entry));
    }

    if !resolved_targets
        .iter()
        .any(|(_, entry)| !entry.drag_keyframes.is_empty())
    {
        return Ok(());
    }

    let cursor_vo = session.import_cursor_overlay()?;
    let cursor_layer: u32 = cursor_vo.value.parse().map_err(|e| {
        CompositorDomainError::Validation(format!(
            "invalid cursor layer id '{}': {e}",
            cursor_vo.value
        ))
    })?;

    let mut raw_windows: Vec<(u64, u64)> = Vec::new();
    let mut cursor_times = Vec::new();
    for i in 0..resolved_targets.len() {
        let (ec_layer, entry) = &resolved_targets[i];
        let (in_sec, out_sec) = clamp_times[i];
        let layer_ref = entry.layer_id.as_str();
        if entry.drag_keyframes.is_empty() {
            continue;
        }
        let mut min_frame = u64::MAX;
        let mut max_frame = 0_u64;

        let mut target_times = Vec::new();
        for kf in &entry.drag_keyframes {
            let x = offset_x + kf.x * fit_scale;
            let y = offset_y + kf.y * fit_scale;
            let layer_time =
                clamp_key_time(kf.frame as f64 / fps_f64, in_sec, out_sec, Some(layer_ref));

            session_apply_vec3_keyframe(
                session,
                *ec_layer,
                "transform/position",
                layer_time,
                [x, y, 0.0],
            )?;
            session_apply_vec3_keyframe(
                session,
                cursor_layer,
                "transform/position",
                layer_time,
                [x, y, 0.0],
            )?;

            target_times.push(layer_time);
            let frame = (layer_time * fps_f64).round() as u64;
            min_frame = min_frame.min(frame);
            max_frame = max_frame.max(frame);
        }
        session.exec(
            "keys.interpolation",
            linear_position_keys(*ec_layer, target_times.iter().copied()),
        )?;
        cursor_times.extend(target_times);
        raw_windows.push((min_frame, max_frame));
    }

    session.exec(
        "keys.interpolation",
        linear_position_keys(cursor_layer, cursor_times),
    )?;

    for (first_frame, last_frame) in EffectcraftKeyframes::coalesce_drag_windows(&raw_windows) {
        if first_frame > 0 {
            session_apply_scalar_keyframe(
                session,
                cursor_layer,
                "transform/opacity",
                (first_frame - 1) as f64 / fps_f64,
                0.0,
            )?;
        }
        session_apply_scalar_keyframe(
            session,
            cursor_layer,
            "transform/opacity",
            first_frame as f64 / fps_f64,
            100.0,
        )?;
        if last_frame > first_frame {
            session_apply_scalar_keyframe(
                session,
                cursor_layer,
                "transform/opacity",
                last_frame as f64 / fps_f64,
                100.0,
            )?;
        }
        session_apply_scalar_keyframe(
            session,
            cursor_layer,
            "transform/opacity",
            (last_frame + 1) as f64 / fps_f64,
            0.0,
        )?;
    }

    Ok(())
}

/// Derive a [`RoundedRectRevealConfig`] from `scripting-manifest.json` layer bounds
/// (or `motion_kfs` span fallback) and the composition `fit_transform`.
#[must_use]
pub fn mask_reveal_config_for_layer(
    layer_id: &str,
    manifest_layers: &[Value],
    motion_kfs: &[crate::taxonomy_compositor_vo::MotionKeyframeVO],
    fps: f64,
    fit_transform: (f64, f64, f64),
) -> crate::taxonomy_compositor_vo::RoundedRectRevealConfig {
    mask_reveal_config_for_stroke(
        layer_id,
        manifest_layers,
        motion_kfs,
        fps,
        fit_transform,
        None,
    )
}

pub(crate) fn mask_reveal_config_for_stroke(
    layer_id: &str,
    manifest_layers: &[Value],
    motion_kfs: &[crate::taxonomy_compositor_vo::MotionKeyframeVO],
    fps: f64,
    fit_transform: (f64, f64, f64),
    stroke: Option<psd_shared::taxonomy_common_vo::BrushStrokeVO>,
) -> crate::taxonomy_compositor_vo::RoundedRectRevealConfig {
    use crate::taxonomy_compositor_vo::{RoundedRectRevealConfig, SweepAxis};

    let fit_scale = fit_transform.0;
    let offset_y = fit_transform.2;
    let bounds = manifest_layers
        .iter()
        .find(|l| l.get("id").and_then(|v| v.as_str()) == Some(layer_id))
        .and_then(|l| l.get("bounds"));
    let offset_x = fit_transform.1;
    let (sweep_axis, cross_axis_size) = if let Some(stroke) = stroke {
        (
            stroke.axis,
            stroke.diameter_psd * fit_scale * BRUSH_MATTE_CROSS_SCALE / BRUSH_RING_CROSS_SCALE,
        )
    } else if let Some(b) = bounds {
        let w = b.get("width").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let h = b.get("height").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let axis = if w >= h {
            SweepAxis::Horizontal
        } else {
            SweepAxis::Vertical
        };
        // Keep the ring proportional even for small designs so it fits
        // within the animator's proportional clearance at both ends.
        let cross = w.min(h) * fit_scale * BRUSH_MATTE_CROSS_SCALE;
        (axis, if cross > 0.0 { cross } else { 20.0 })
    } else {
        let sweep_axis = if let (Some(first), Some(last)) = (motion_kfs.first(), motion_kfs.last())
        {
            if (last.x - first.x).abs() >= (last.y - first.y).abs() {
                SweepAxis::Horizontal
            } else {
                SweepAxis::Vertical
            }
        } else {
            SweepAxis::Horizontal
        };
        (sweep_axis, (200.0 * fit_scale).max(20.0))
    };
    // Direction detection inlined here instead of importing from the
    // capability layer (AES201: utility must not depend on capabilities).
    fn sweep_runs_forward(
        sweep_axis: &SweepAxis,
        motion_kfs: &[crate::taxonomy_compositor_vo::MotionKeyframeVO],
    ) -> bool {
        match (motion_kfs.first(), motion_kfs.last()) {
            (Some(first), Some(last)) => match sweep_axis {
                SweepAxis::Vertical => last.y >= first.y,
                SweepAxis::Horizontal => last.x >= first.x,
            },
            _ => true,
        }
    }

    let forward = sweep_runs_forward(&sweep_axis, motion_kfs);

    let mut position_y_anchor = if let Some(b) = bounds {
        let y = b.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let h = b.get("height").and_then(|v| v.as_f64()).unwrap_or(0.0);
        if sweep_axis == SweepAxis::Horizontal {
            // Horizontal: capsule centered vertically on the layer.
            (y + h / 2.0) * fit_scale + offset_y
        } else if forward {
            // Vertical forward: capsule pinned to the layer's top edge.
            y * fit_scale + offset_y
        } else {
            // Vertical reverse: capsule pinned to the layer's bottom edge.
            (y + h) * fit_scale + offset_y
        }
    } else {
        0.0
    };
    let mut position_x_anchor = if let Some(b) = bounds {
        let x = b.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let w = b.get("width").and_then(|v| v.as_f64()).unwrap_or(0.0);
        if sweep_axis == SweepAxis::Vertical {
            // Vertical: capsule centered horizontally on the layer.
            (x + w / 2.0) * fit_scale + offset_x
        } else if forward {
            // Horizontal forward: capsule pinned to the layer's left edge.
            x * fit_scale + offset_x
        } else {
            // Horizontal reverse: capsule pinned to the layer's right edge.
            (x + w) * fit_scale + offset_x
        }
    } else {
        0.0
    };
    if let (Some(first), Some(last)) = (motion_kfs.first(), motion_kfs.last()) {
        let (anchor, start, end, origin_key, length_key, offset) = match sweep_axis {
            SweepAxis::Horizontal => (
                &mut position_x_anchor,
                first.x,
                last.x,
                "x",
                "width",
                offset_x,
            ),
            SweepAxis::Vertical => (
                &mut position_y_anchor,
                first.y,
                last.y,
                "y",
                "height",
                offset_y,
            ),
        };
        let start = offset + start * fit_scale;
        let end = offset + end * fit_scale;
        let direction = if forward { 1.0 } else { -1.0 };
        if bounds.is_none() || direction * (start - *anchor) < 0.0 {
            *anchor = start;
        }
        if let Some(bounds) = bounds {
            let origin = bounds
                .get(origin_key)
                .and_then(Value::as_f64)
                .unwrap_or(0.0);
            let length = bounds
                .get(length_key)
                .and_then(Value::as_f64)
                .unwrap_or(0.0);
            let exit_edge = offset + (origin + if forward { length } else { 0.0 }) * fit_scale;
            // Inset the rounded cap inside the brush ring. For strokes with
            // less clearance, keep the design inside the capsule at the end.
            let end_of_straight_section = *anchor + (end - start);
            let lag = (direction * (end_of_straight_section - exit_edge))
                .clamp(0.0, cross_axis_size * BRUSH_REVEAL_CAP_LAG_RATIO);
            *anchor -= direction * lag;
        }
    }
    RoundedRectRevealConfig {
        sweep_axis,
        fps,
        shape_name: brush_reveal_shape_name(layer_id),
        roundedness: 100,
        fit_transform,
        cross_axis_size,
        position_y_anchor,
        position_x_anchor,
    }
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

/// Bind any unmapped `manifest_layers` IDs to the single synthetic layer
/// created by the `Fake` transport's `file.import` stub.
pub fn bind_fake_manifest_layer_fallback(
    layer_mapping: &mut std::collections::HashMap<String, u32>,
    manifest_layers: &[serde_json::Value],
) {
    let Some(&fallback_layer_id) = layer_mapping.values().next() else {
        return;
    };
    for manifest_layer in manifest_layers {
        if let Some(mid) = manifest_layer
            .get("id")
            .and_then(|v| v.as_str())
            .filter(|mid| !mid.is_empty())
        {
            layer_mapping
                .entry(mid.to_owned())
                .or_insert(fallback_layer_id);
        }
    }
}

/// Plan EffectCraft keyframe operations for the shared brush overlay layer.
///
/// Returns an empty vector when `layers` contains no motion or brush keyframes,
/// allowing callers to skip importing `brush.png`.
///
/// `cross_axes` maps each manifest layer id to its cross-axis size in
/// composition pixels (the design's perpendicular dimension × fit × 1.2).
/// Size the brush footage so its inner ring is wider than the design.
#[must_use]
pub fn plan_brush_keyframes(
    layers: &[BrushLayerManifest],
    fps: f64,
    fit_transform: (f64, f64, f64),
    cross_axes: &std::collections::HashMap<String, f64>,
) -> Vec<BrushKeyframeOp> {
    let windows: Vec<(i64, i64)> = layers
        .iter()
        .filter_map(|layer| {
            let frames = layer
                .motion_keyframes
                .iter()
                .map(|mk| mk.frame)
                .chain(layer.brush_keyframes.iter().map(|bk| bk.frame));
            let min_f = frames.clone().min()?;
            let max_f = frames.max()?;
            Some((min_f, max_f))
        })
        .collect();
    if windows.is_empty() {
        return Vec::new();
    }

    let (fit_scale, offset_x, offset_y) = fit_transform;
    // Per-layer cross-axis in comp px; default to fit_scale so the brush
    // still shows something sensible when the manifest has no bounds.
    let default_cross = 200.0 * fit_scale;
    let scale_for_cross = |cross: f64| cross / BRUSH_ASSET_SIZE_PX * 100.0;
    let mut ops = Vec::new();

    // Hide brush outside stroke windows.
    for frame in EffectcraftKeyframes::brush_hide_opacity_frames(&windows) {
        ops.push(BrushKeyframeOp::Scalar {
            path: "transform/opacity",
            time_sec: frame as f64 / fps,
            value: 0.0,
        });
    }

    for layer in layers {
        // Per-layer cross-axis: prefer the design bounds, fall back to default.
        let ring_width = layer
            .brush_stroke
            .map(|stroke| stroke.diameter_psd * fit_scale)
            .or_else(|| {
                cross_axes
                    .get(&layer.layer_id)
                    .map(|cross| cross / BRUSH_MATTE_CROSS_SCALE * BRUSH_RING_CROSS_SCALE)
            })
            .unwrap_or(default_cross);
        let layer_scale = [
            scale_for_cross(ring_width),
            scale_for_cross(ring_width),
            100.0,
        ];

        // First and last frame across both motion and brush keyframes.
        let first_frame = layer
            .motion_keyframes
            .first()
            .map(|mk| mk.frame)
            .or_else(|| layer.brush_keyframes.first().map(|bk| bk.frame));
        let last_frame = layer
            .motion_keyframes
            .last()
            .map(|mk| mk.frame)
            .or_else(|| layer.brush_keyframes.last().map(|bk| bk.frame));

        // Scale keyframe at first and last frame only; scale never follows bk.size.
        if let Some(first) = first_frame {
            ops.push(BrushKeyframeOp::Vec3 {
                path: "transform/scale",
                time_sec: first as f64 / fps,
                value: layer_scale,
            });
        }
        if let (Some(first), Some(last)) = (first_frame, last_frame)
            && last != first
        {
            ops.push(BrushKeyframeOp::Vec3 {
                path: "transform/scale",
                time_sec: last as f64 / fps,
                value: layer_scale,
            });
        }

        for mk in &layer.motion_keyframes {
            let time_sec = mk.frame as f64 / fps;
            ops.push(BrushKeyframeOp::Vec3 {
                path: "transform/position",
                time_sec,
                value: [
                    offset_x + mk.x * fit_scale,
                    offset_y + mk.y * fit_scale,
                    0.0,
                ],
            });
            // Opacity from mk.opacity only when no brush keyframes exist.
            if layer.brush_keyframes.is_empty() {
                ops.push(BrushKeyframeOp::Scalar {
                    path: "transform/opacity",
                    time_sec,
                    value: mk.opacity.clamp(0.0, 1.0) * 100.0,
                });
            }
        }

        for bk in &layer.brush_keyframes {
            let time_sec = bk.frame as f64 / fps;
            // Scale without bk.size modulation: same layer_scale at bk frames.
            ops.push(BrushKeyframeOp::Vec3 {
                path: "transform/scale",
                time_sec,
                value: layer_scale,
            });
            ops.push(BrushKeyframeOp::Scalar {
                path: "transform/opacity",
                time_sec,
                value: bk.opacity.clamp(0.0, 1.0) * 100.0,
            });
        }
    }

    ops
}

/// Apply parsed brush manifest keyframes to a persistent EffectCraft session.
///
/// `layer_active_ranges` clamps `prop.addKey` times into each layer's active
/// span. Scale-key endpoints follow input order (`first()`/`last()` of each
/// keyframe vec); the opacity hide-window follows `min()`/`max()` across both.
pub fn session_apply_brush_manifest(
    session: &mut dyn crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol,
    layers: &[BrushLayerManifest],
    fps_f64: f64,
    fit_transform: (f64, f64, f64),
    cross_axes: &std::collections::HashMap<String, f64>,
    layer_active_ranges: &std::collections::HashMap<String, (f64, f64)>,
) -> Result<(), CompositorDomainError> {
    let mut layers = layers.to_vec();
    clamp_brush_keyframes(&mut layers, fps_f64, layer_active_ranges);
    session_apply_ranged_brush_manifest(session, &layers, fps_f64, fit_transform, cross_axes)
}

/// Apply the same active frame range to the brush overlay and its matte.
pub(crate) fn clamp_brush_keyframes(
    layers: &mut [BrushLayerManifest],
    fps_f64: f64,
    layer_active_ranges: &std::collections::HashMap<String, (f64, f64)>,
) {
    for layer in layers {
        if layer.motion_keyframes.is_empty() && layer.brush_keyframes.is_empty() {
            continue;
        }
        let (in_sec, out_sec) = layer_active_ranges
            .get(&layer.layer_id)
            .copied()
            .unwrap_or((0.0, f64::INFINITY));
        let layer_ref = layer.layer_id.as_str();
        let clamp_to_frame = |frame: i64| -> i64 {
            // Lossless frame round-trip for integer fps (the production case);
            // at non-integer fps the engine snaps to frame boundaries anyway.
            (clamp_key_time(frame as f64 / fps_f64, in_sec, out_sec, Some(layer_ref)) * fps_f64)
                .round() as i64
        };
        for mk in &mut layer.motion_keyframes {
            mk.frame = clamp_to_frame(mk.frame);
        }
        for bk in &mut layer.brush_keyframes {
            bk.frame = clamp_to_frame(bk.frame);
        }
    }
}

pub(crate) fn session_apply_ranged_brush_manifest(
    session: &mut dyn crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol,
    layers: &[BrushLayerManifest],
    fps_f64: f64,
    fit_transform: (f64, f64, f64),
    cross_axes: &std::collections::HashMap<String, f64>,
) -> Result<(), CompositorDomainError> {
    if layers.is_empty() {
        return Ok(());
    }
    let ops = plan_brush_keyframes(layers, fps_f64, fit_transform, cross_axes);
    if ops.is_empty() {
        tracing::warn!("Brush manifest has no keyframes; skipping brush overlay import");
        return Ok(());
    }
    let brush_layer_vo = session.import_brush_overlay()?;
    let brush_layer: u32 = brush_layer_vo.value.parse().map_err(|e| {
        CompositorDomainError::Validation(format!(
            "invalid brush layer id '{}': {e}",
            brush_layer_vo.value
        ))
    })?;
    let mut position_times = Vec::new();
    for op in ops {
        match op {
            BrushKeyframeOp::Scalar {
                path,
                time_sec,
                value,
            } => session_apply_scalar_keyframe(session, brush_layer, path, time_sec, value)?,
            BrushKeyframeOp::Vec3 {
                path,
                time_sec,
                value,
            } => {
                session_apply_vec3_keyframe(session, brush_layer, path, time_sec, value)?;
                if path == "transform/position" {
                    position_times.push(time_sec);
                }
            }
        }
    }
    if !position_times.is_empty() {
        session.exec(
            "keys.interpolation",
            linear_position_keys(brush_layer, position_times),
        )?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::clamp_key_time;

    #[test]
    fn clamps_below_range_to_in_sec() {
        assert_eq!(clamp_key_time(0.5, 1.0, 2.0, None), 1.0);
    }

    #[test]
    fn keeps_in_range_time_unchanged() {
        assert_eq!(clamp_key_time(1.5, 1.0, 2.0, None), 1.5);
    }

    #[test]
    fn clamps_above_range_to_out_sec() {
        assert_eq!(clamp_key_time(3.0, 1.0, 2.0, None), 2.0);
    }

    #[test]
    fn inverted_range_returns_time_unchanged() {
        assert_eq!(clamp_key_time(1.5, 2.0, 1.0, Some("layer_1")), 1.5);
        // Zero-width and non-finite *bounds* are likewise inert.
        assert_eq!(clamp_key_time(0.5, 2.0, 2.0, None), 0.5);
        assert_eq!(clamp_key_time(0.5, f64::INFINITY, f64::INFINITY, None), 0.5);
    }
}
