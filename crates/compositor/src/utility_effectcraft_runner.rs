//! EffectCraft runner utility for compositor capabilities.
//!
//! Stateless helper function for invoking `effectcraft-cli` from compositor capabilities.
//! All capabilities use this to avoid duplicate `run_effectcraft` implementations.

use crate::taxonomy_compositor_constant::{BRUSH_ASSET_SIZE_PX, COMP_CENTER_X, COMP_CENTER_Y};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{BrushKeyframeOp, BrushLayerManifest};
use psd_animator::{CAMERA_ZOOM_MAX, CAMERA_ZOOM_MIN};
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
pub fn layer_manifest_key(name: &str) -> String {
    let base = clean_imported_layer_name(name);
    let Some(num) = base
        .rsplit_once(' ')
        .and_then(|(_, rest)| rest.parse::<usize>().ok())
    else {
        return String::new();
    };
    format!("layer_{num}")
}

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

/// Apply the camera-manifest keyframes to a persistent session: create the
/// `Main Camera` layer, then add position/orientation/poi/zoom keyframes.
pub fn session_apply_camera_manifest(
    session: &mut dyn crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol,
    camera_manifest_path: &Path,
    fps_f64: f64,
) -> Result<(), CompositorDomainError> {
    if !camera_manifest_path.is_file() {
        return Ok(());
    }
    // Malformed camera manifest: degrade to a warning, mirroring the
    // `read_camera_manifest_three_d_layers` pattern — a corrupt manifest must
    // not block the whole render.
    let Some(content) = std::fs::read_to_string(camera_manifest_path).ok() else {
        tracing::warn!(
            "Failed to read camera manifest {camera_manifest_path:?}; skipping camera keyframes"
        );
        return Ok(());
    };
    let Some(value) = serde_json::from_str::<Value>(&content).ok() else {
        tracing::warn!(
            "Invalid camera manifest JSON in {camera_manifest_path:?}; skipping camera keyframes"
        );
        return Ok(());
    };
    let Some(entries) = value.get("camera_keyframes").and_then(|v| v.as_array()) else {
        tracing::warn!(
            "camera_keyframes array not found in {camera_manifest_path:?}; skipping camera keyframes"
        );
        return Ok(());
    };
    if entries.is_empty() {
        return Ok(());
    }
    let cam_res = session.exec(
        "layer.newCamera",
        json!({"name": "Main Camera", "preset": "50mm"}),
    )?;
    let camera_layer = parse_effectcraft_layer_id(&cam_res).ok_or_else(|| {
        CompositorDomainError::Validation(
            "EffectCraft layer.newCamera returned no layer id".to_owned(),
        )
    })?;
    // Comp is 1080×1920 → center (COMP_CENTER_X, COMP_CENTER_Y). Manifest x/y
    // are offsets from that center; positive manifest z = distance into the
    // scene, so the camera position z is negated while the point-of-interest
    // z is kept.
    for entry in entries {
        let frame = entry.get("frame").and_then(|v| v.as_u64()).unwrap_or(0);
        let time = frame as f64 / fps_f64;
        if let Some(pos) = entry.get("camera_position") {
            let val = [
                COMP_CENTER_X + read_axis(pos, "x"),
                COMP_CENTER_Y + read_axis(pos, "y"),
                -read_axis(pos, "z"),
            ];
            session_apply_vec3_keyframe(session, camera_layer, "transform/position", time, val)?;
        }
        if let Some(rot) = entry.get("camera_orientation") {
            // EffectCraft transform/orientation is a vec3 of degrees.
            let val = [
                read_axis(rot, "x"),
                read_axis(rot, "y"),
                read_axis(rot, "z"),
            ];
            session_apply_vec3_keyframe(session, camera_layer, "transform/orientation", time, val)?;
        }
        if let Some(target) = entry.get("camera_pointofinterest") {
            let val = [
                COMP_CENTER_X + read_axis(target, "x"),
                COMP_CENTER_Y + read_axis(target, "y"),
                read_axis(target, "z"),
            ];
            session_apply_vec3_keyframe(session, camera_layer, "transform/poi", time, val)?;
        }
        if let Some(zoom) = entry.get("camera_zoom").and_then(|v| v.as_f64()) {
            // 1500.0 = 50mm baseline at 1080 px comp width; camera_zoom is a multiplier over it.
            // Warn-only when the multiplier leaves the animator's own clamp range
            // (CAMERA_ZOOM_MIN..=CAMERA_ZOOM_MAX): a hand-written manifest could
            // carry an out-of-range value, but the keyframe is written verbatim.
            let zoom_min = f64::from(CAMERA_ZOOM_MIN);
            let zoom_max = f64::from(CAMERA_ZOOM_MAX);
            if zoom < zoom_min || zoom > zoom_max {
                tracing::warn!(
                    "camera_zoom {zoom} is outside the animator's {zoom_min}..={zoom_max} clamp range; camera framing may be off"
                );
            }
            session_apply_scalar_keyframe(
                session,
                camera_layer,
                "cameraOptions/zoom",
                time,
                1500.0 * zoom,
            )?;
        }
    }
    Ok(())
}

/// Read a scalar axis from a manifest coordinate object, defaulting to 0.0.
fn read_axis(obj: &Value, axis: &str) -> f64 {
    obj.get(axis).and_then(|v| v.as_f64()).unwrap_or(0.0)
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
) -> Result<(), CompositorDomainError> {
    if !drag_manifest_path.is_file() {
        return Ok(());
    }
    let (fit_scale, offset_x, offset_y) = fit_transform;
    let drag_layers = EffectcraftKeyframes::parse_drag_manifest_layers(drag_manifest_path)?;

    let mut resolved_targets = Vec::with_capacity(drag_layers.len());
    for entry in drag_layers {
        let Some(ec_layer) = layer_mapping.get(&entry.layer_id) else {
            return Err(CompositorDomainError::Validation(format!(
                "drag manifest references unknown layer id: {}",
                entry.layer_id
            )));
        };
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
    for (ec_layer, entry) in resolved_targets {
        if entry.drag_keyframes.is_empty() {
            continue;
        }
        let mut min_frame = u64::MAX;
        let mut max_frame = 0_u64;

        for kf in entry.drag_keyframes {
            let x = offset_x + kf.x * fit_scale;
            let y = offset_y + kf.y * fit_scale;
            let time = kf.frame as f64 / fps_f64;

            session_apply_vec3_keyframe(
                session,
                ec_layer,
                "transform/position",
                time,
                [x, y, 0.0],
            )?;
            session_apply_vec3_keyframe(
                session,
                cursor_layer,
                "transform/position",
                time,
                [x, y, 0.0],
            )?;

            min_frame = min_frame.min(kf.frame);
            max_frame = max_frame.max(kf.frame);
        }
        raw_windows.push((min_frame, max_frame));
    }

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
    use crate::taxonomy_compositor_vo::{RoundedRectRevealConfig, SweepAxis};

    let fit_scale = fit_transform.0;
    let offset_y = fit_transform.2;
    let bounds = manifest_layers
        .iter()
        .find(|l| l.get("id").and_then(|v| v.as_str()) == Some(layer_id))
        .and_then(|l| l.get("bounds"));
    let offset_x = fit_transform.1;
    let (sweep_axis, cross_axis_size) = if let Some(b) = bounds {
        let w = b.get("width").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let h = b.get("height").and_then(|v| v.as_f64()).unwrap_or(0.0);
        if w >= h {
            // Horizontal: layer is wider than tall; grow left->right. The
            // capsule sits at the bottom edge so the sweep reveals upward.
            (SweepAxis::Horizontal, (h * fit_scale * 1.2).max(20.0))
        } else {
            (SweepAxis::Vertical, (w * fit_scale * 1.2).max(20.0))
        }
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
    // Spawn point: where the capsule's pivot sits on the design edge.
    // All values are relative to the design's comp-space bounds.
    //
    // Direction is detected from motion keyframes:
    //   - Vertical forward  (top→bottom):  pivot at top edge,
    //     position_y = design top edge; capsule grows downward.
    //   - Vertical reverse  (bottom→top):  pivot at bottom edge,
    //     position_y = design bottom edge; capsule grows upward.
    //   - Horizontal forward (left→right): pivot at left edge,
    //     position_x = design left edge; capsule grows rightward.
    //   - Horizontal reverse (right→left): pivot at right edge,
    //     position_x = design right edge; capsule grows leftward.
    //
    // The cross-axis position is always centered on the design:
    //   - Vertical sweeps: position_x = design center x
    //   - Horizontal sweeps: position_y = design center y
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

    let position_y_anchor = if let Some(b) = bounds {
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
    let position_x_anchor = if let Some(b) = bounds {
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
    RoundedRectRevealConfig {
        sweep_axis,
        fps,
        shape_name: format!("BrushReveal_{layer_id}"),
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
/// The brush ring scale is `cross_axis / BRUSH_ASSET_SIZE_PX * 100`, so the
/// brush grows with the design instead of being fixed.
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
        let layer_cross = cross_axes
            .get(&layer.layer_id)
            .copied()
            .unwrap_or(default_cross);
        let layer_scale = [
            scale_for_cross(layer_cross),
            scale_for_cross(layer_cross),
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
pub fn session_apply_brush_manifest(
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
            } => session_apply_vec3_keyframe(session, brush_layer, path, time_sec, value)?,
        }
    }
    Ok(())
}
