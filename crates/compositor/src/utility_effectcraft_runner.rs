//! EffectCraft runner utility for compositor capabilities.
//!
//! Stateless helper function for invoking `effectcraft-cli` from compositor capabilities.
//! All capabilities use this to avoid duplicate `run_effectcraft` implementations.

use crate::taxonomy_compositor_error::CompositorDomainError;
use serde_json::{Value, json};
use std::path::Path;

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
        let stdout = String::from_utf8_lossy(&output.stdout);
        let detail = if stderr.trim().is_empty() {
            stdout.trim()
        } else {
            stderr.trim()
        };
        let cmd_label = args.iter().take(2).copied().collect::<Vec<_>>().join(" ");
        let code = output
            .status
            .code()
            .map_or_else(|| "signal".to_owned(), |c| c.to_string());
        return Err(CompositorDomainError::Validation(format!(
            "effectcraft-cli ({cmd_label}) failed (exit {code}): {detail}"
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

/// Compute uniform scale and center offset to fit a PSD canvas `(psd_w, psd_h)`
/// inside the target EffectCraft composition `(comp_w, comp_h)`.
///
/// Returns `(fit_scale, offset_x, offset_y)`. When any dimension is non-finite
/// or `<= 0.0`, returns `(1.0, 0.0, 0.0)`.
#[must_use]
pub fn compute_psd_fit_transform(
    psd_w: f64,
    psd_h: f64,
    comp_w: f64,
    comp_h: f64,
) -> (f64, f64, f64) {
    if !psd_w.is_finite()
        || !psd_h.is_finite()
        || !comp_w.is_finite()
        || !comp_h.is_finite()
        || psd_w <= 0.0
        || psd_h <= 0.0
        || comp_w <= 0.0
        || comp_h <= 0.0
    {
        return (1.0, 0.0, 0.0);
    }
    let scale = (comp_w / psd_w).min(comp_h / psd_h);
    let offset_x = (comp_w - psd_w * scale) * 0.5;
    let offset_y = (comp_h - psd_h * scale) * 0.5;
    (scale, offset_x, offset_y)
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
/// result. Supported shapes: `{"result": {"id": N}}` (subprocess), `{"id": N}`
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
    let content = std::fs::read_to_string(camera_manifest_path).map_err(|e| {
        CompositorDomainError::Validation(format!("Failed to read camera manifest: {e}"))
    })?;
    let value: Value = serde_json::from_str(&content).map_err(|e| {
        CompositorDomainError::Validation(format!("Invalid camera manifest JSON: {e}"))
    })?;
    let entries = value
        .get("camera_keyframes")
        .and_then(|v| v.as_array())
        .ok_or_else(|| {
            CompositorDomainError::Validation(
                "camera_keyframes array not found in camera-manifest.json".to_owned(),
            )
        })?;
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
    let rad = std::f64::consts::PI / 180.0;
    for entry in entries {
        let frame = entry.get("frame").and_then(|v| v.as_u64()).unwrap_or(0);
        let time = frame as f64 / fps_f64;
        if let Some(pos) = entry.get("position") {
            let val = [
                540.0 + pos.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0),
                960.0 + pos.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0),
                -pos.get("z").and_then(|v| v.as_f64()).unwrap_or(0.0).abs(),
            ];
            session_apply_vec3_keyframe(session, camera_layer, "transform/position", time, val)?;
        }
        if let Some(rot) = entry.get("rotation") {
            let val = [
                rot.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0) * rad,
                rot.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0) * rad,
                0.0,
            ];
            session_apply_vec3_keyframe(session, camera_layer, "transform/orientation", time, val)?;
        }
        if let Some(target) = entry.get("target") {
            let val = [
                540.0 + target.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0),
                960.0 + target.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0),
                target.get("z").and_then(|v| v.as_f64()).unwrap_or(0.0),
            ];
            session_apply_vec3_keyframe(session, camera_layer, "transform/poi", time, val)?;
        }
        if let Some(zoom) = entry.get("scale").and_then(|v| v.as_f64()) {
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

/// Parse `drag-manifest.json` with strict field validation.
pub(crate) fn parse_drag_manifest_layers(
    path: &Path,
) -> Result<Vec<crate::taxonomy_compositor_vo::ParsedDragLayer>, CompositorDomainError> {
    let content = std::fs::read_to_string(path).map_err(|e| {
        CompositorDomainError::Validation(format!("Failed to read drag manifest: {e}"))
    })?;
    let value: Value = serde_json::from_str(&content).map_err(|e| {
        CompositorDomainError::Validation(format!("Invalid drag manifest JSON: {e}"))
    })?;
    let drag_layers = value
        .get("drag_layers")
        .and_then(|v| v.as_array())
        .ok_or_else(|| {
            CompositorDomainError::Validation("drag_layers array not found".to_owned())
        })?;

    drag_layers
        .iter()
        .map(|layer| {
            let layer_id = layer
                .get("layer_id")
                .and_then(|v| v.as_str())
                .ok_or_else(|| {
                    CompositorDomainError::Validation("drag layer missing layer_id".to_owned())
                })?
                .to_owned();
            let drag_keyframes = layer
                .get("drag_keyframes")
                .and_then(|v| v.as_array())
                .ok_or_else(|| {
                    CompositorDomainError::Validation("drag_keyframes array not found".to_owned())
                })?
                .iter()
                .map(|kf| {
                    let frame = kf.get("frame").and_then(|v| v.as_u64()).ok_or_else(|| {
                        CompositorDomainError::Validation("invalid drag keyframe frame".to_owned())
                    })?;
                    let x = kf.get("x").and_then(|v| v.as_f64()).ok_or_else(|| {
                        CompositorDomainError::Validation("invalid drag keyframe x".to_owned())
                    })?;
                    let y = kf.get("y").and_then(|v| v.as_f64()).ok_or_else(|| {
                        CompositorDomainError::Validation("invalid drag keyframe y".to_owned())
                    })?;
                    Ok(crate::taxonomy_compositor_vo::ParsedDragKeyframe { frame, x, y })
                })
                .collect::<Result<Vec<_>, CompositorDomainError>>()?;
            Ok(crate::taxonomy_compositor_vo::ParsedDragLayer {
                layer_id,
                drag_keyframes,
            })
        })
        .collect()
}

/// Coalesce overlapping or adjacent `[first_frame, last_frame]` drag windows
/// so consecutive/overlapping drags do not overwrite each other's opacity
/// keyframes on the shared cursor layer.
pub(crate) fn coalesce_drag_windows(windows: &[(u64, u64)]) -> Vec<(u64, u64)> {
    if windows.is_empty() {
        return Vec::new();
    }
    let mut sorted = windows.to_vec();
    sorted.sort_unstable();
    let mut merged: Vec<(u64, u64)> = Vec::with_capacity(sorted.len());
    for (start, end) in sorted {
        if let Some(last) = merged.last_mut()
            && start <= last.1.saturating_add(1)
        {
            last.1 = last.1.max(end);
        } else {
            merged.push((start, end));
        }
    }
    merged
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
    let drag_layers = parse_drag_manifest_layers(drag_manifest_path)?;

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

    for (first_frame, last_frame) in coalesce_drag_windows(&raw_windows) {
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

/// Parse `brush-manifest.json` into typed layer entries.
pub fn parse_brush_manifest(
    path: &Path,
) -> Result<Vec<crate::taxonomy_compositor_vo::BrushLayerManifest>, CompositorDomainError> {
    use crate::taxonomy_compositor_vo::{BrushKeyframeVO, BrushLayerManifest, MotionKeyframeVO};

    let content = std::fs::read_to_string(path).map_err(|e| {
        CompositorDomainError::Validation(format!("Failed to read brush manifest: {e}"))
    })?;
    let value: Value = serde_json::from_str(&content).map_err(|e| {
        CompositorDomainError::Validation(format!("Invalid brush manifest JSON: {e}"))
    })?;

    let layers = value
        .get("brush_layers")
        .and_then(|v| v.as_array())
        .ok_or_else(|| {
            CompositorDomainError::Validation("brush_layers array not found".to_owned())
        })?
        .iter()
        .filter_map(|layer| {
            let layer_id = layer
                .get("layer_id")
                .and_then(|v| v.as_str())
                .unwrap_or_default()
                .to_owned();
            let motion_kfs = layer
                .get("motion_keyframes")
                .and_then(|v| v.as_array())?
                .iter()
                .filter_map(|kf| {
                    Some(MotionKeyframeVO::new(
                        kf.get("frame")?.as_i64()?,
                        kf.get("x")?.as_f64()?,
                        kf.get("y")?.as_f64()?,
                        kf.get("opacity").and_then(|v| v.as_f64()).unwrap_or(1.0),
                    ))
                })
                .collect();

            let brush_kfs = layer
                .get("brush_keyframes")
                .and_then(|v| v.as_array())
                .map(|arr| {
                    arr.iter()
                        .filter_map(|kf| {
                            Some(BrushKeyframeVO::new(
                                kf.get("frame")?.as_i64()?,
                                kf.get("pressure").and_then(|v| v.as_f64()).unwrap_or(1.0),
                                kf.get("size").and_then(|v| v.as_f64()).unwrap_or(100.0),
                                kf.get("opacity").and_then(|v| v.as_f64()).unwrap_or(1.0),
                            ))
                        })
                        .collect()
                })
                .unwrap_or_default();

            Some(BrushLayerManifest {
                layer_id,
                motion_keyframes: motion_kfs,
                brush_keyframes: brush_kfs,
            })
        })
        .collect();

    Ok(layers)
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
    let bounds = manifest_layers
        .iter()
        .find(|l| l.get("id").and_then(|v| v.as_str()) == Some(layer_id))
        .and_then(|l| l.get("bounds"));
    let (sweep_axis, cross_axis_size) = if let Some(b) = bounds {
        let w = b.get("width").and_then(|v| v.as_f64()).unwrap_or(0.0);
        let h = b.get("height").and_then(|v| v.as_f64()).unwrap_or(0.0);
        if w >= h {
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
    RoundedRectRevealConfig {
        sweep_axis,
        fps,
        shape_name: format!("BrushReveal_{layer_id}"),
        roundedness: 100,
        fit_transform,
        cross_axis_size,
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
