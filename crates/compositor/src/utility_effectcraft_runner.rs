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
            CompositorDomainError::Validation(format!("Failed to spawn effectcraft-cli: {e}"))
        })?;
    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        return Err(CompositorDomainError::Validation(format!(
            "effectcraft-cli failed: {stderr}"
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

/// Convert a PSD layer name to the manifest's canonical layer id.
pub fn layer_manifest_key(name: &str) -> String {
    let base = name
        .split('/')
        .next()
        .unwrap_or(name)
        .split('\\')
        .next()
        .unwrap_or(name);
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

/// Parse a layer id from an EffectCraft `layer.addItem`/`layer.newCamera` result.
/// Probe order mirrors `parse_layer_id` in the Subprocess importer
/// (`capabilities_compositor_importer.rs`), including the `{"result":
/// {"layer": N}}` and bare-number shapes.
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

/// Apply one animated vec3 keyframe (toggle animation then add key).
pub fn session_apply_vec3_keyframe(
    session: &mut dyn crate::contract_compositor_protocol::ICompositorEffectcraftSessionProtocol,
    layer: u32,
    prop_path: &str,
    time: f64,
    value: [f64; 3],
) -> Result<(), CompositorDomainError> {
    let params = keyframe_vec3_params(layer, prop_path, time, value);
    let _ = session.exec("prop.toggleAnimation", params.clone());
    session.exec("prop.addKey", params)?;
    Ok(())
}

/// Build a scalar keyframe param payload.
pub fn keyframe_scalar_params(layer: u32, prop_path: &str, time: f64, value: f64) -> Value {
    json!({"layer": layer, "path": prop_path, "time": time, "value": value})
}

/// Apply the camera-manifest keyframes to a persistent session: create the
/// `Main Camera` layer, then add position/orientation/poi/scale keyframes.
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
                pos.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0),
                pos.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0),
                pos.get("z").and_then(|v| v.as_f64()).unwrap_or(0.0),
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
                target.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0),
                target.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0),
                target.get("z").and_then(|v| v.as_f64()).unwrap_or(0.0),
            ];
            session_apply_vec3_keyframe(session, camera_layer, "transform/poi", time, val)?;
        }
        if let Some(zoom) = entry.get("scale").and_then(|v| v.as_f64()) {
            session_apply_vec3_keyframe(
                session,
                camera_layer,
                "transform/scale",
                time,
                [zoom, zoom, zoom],
            )?;
        }
    }
    Ok(())
}
