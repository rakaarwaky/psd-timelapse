//! EffectCraft camera-manifest session driver.
//!
//! Applies `camera-manifest.json` keyframes to a persistent EffectCraft
//! session: creates the `Main Camera` layer, then adds position,
//! orientation, target (poi), and zoom keyframes.

use crate::taxonomy_compositor_error::CompositorDomainError;
use serde_json::{Value, json};
use std::path::Path;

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
    let camera_layer = crate::utility_effectcraft_runner::parse_effectcraft_layer_id(&cam_res)
        .ok_or_else(|| {
            CompositorDomainError::Validation(
                "EffectCraft layer.newCamera returned no layer id".to_owned(),
            )
        })?;
    for entry in entries {
        let frame = entry.get("frame").and_then(|v| v.as_u64()).unwrap_or(0);
        let time = frame as f64 / fps_f64;
        if let Some(pos) = entry.get("position") {
            let val = [
                540.0 + pos.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0),
                960.0 + pos.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0),
                -pos.get("z").and_then(|v| v.as_f64()).unwrap_or(0.0).abs(),
            ];
            crate::utility_effectcraft_keyframes::session_apply_vec3_keyframe(
                session,
                camera_layer,
                "transform/position",
                time,
                val,
            )?;
        }
        if let Some(rot) = entry.get("rotation") {
            // EffectCraft `transform/orientation` is an Angle property and
            // expects degrees, so manifest degree values are passed verbatim.
            let val = [
                rot.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0),
                rot.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0),
                0.0,
            ];
            crate::utility_effectcraft_keyframes::session_apply_vec3_keyframe(
                session,
                camera_layer,
                "transform/orientation",
                time,
                val,
            )?;
        }
        if let Some(target) = entry.get("target") {
            let val = [
                540.0 + target.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0),
                960.0 + target.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0),
                target.get("z").and_then(|v| v.as_f64()).unwrap_or(0.0),
            ];
            crate::utility_effectcraft_keyframes::session_apply_vec3_keyframe(
                session,
                camera_layer,
                "transform/poi",
                time,
                val,
            )?;
        }
        if let Some(zoom) = entry.get("scale").and_then(|v| v.as_f64()) {
            crate::utility_effectcraft_keyframes::session_apply_scalar_keyframe(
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
