//! EffectCraft camera capability.
//!
//! Creates a 3D camera in the active composition over a persistent
//! EffectCraft session and applies camera keyframes from the animator
//! camera manifest.
//!
//! The camera manifest is business-domain input: the key mapping from the
//! manifest keys emitted by `animator::capabilities_manifest_writer`
//! (`camera_position`/`camera_orientation`/`camera_pointofinterest`/
//! `camera_zoom`) onto EffectCraft property paths lives in this capability,
//! not in the stateless `utility_effectcraft_runner` layer (AES403: business
//! decisions belong to capabilities; AES404: utilities carry no business
//! logic).
//!
//! Manifest key mapping (verified against the on-disk writer keys):
//! - `camera_position` `{x,y,z}` → `transform/position`
//!   `[COMP_CENTER_X + x, COMP_CENTER_Y + y, -z]` (comp 1080×1920 center;
//!   positive manifest z = distance into the scene, so the camera position z
//!   is negated; a negative z is negated plainly, not collapsed)
//! - `camera_pointofinterest` `{x,y,z}` → `transform/poi`
//!   `[COMP_CENTER_X + x, COMP_CENTER_Y + y, z]`
//! - `camera_orientation` `{x,y,z}` (Euler degrees) → `transform/orientation`
//!   `[x, y, z]` verbatim (all three axes; omitted axes default to 0.0)
//! - `camera_zoom` (multiplier) → `cameraOptions/zoom` `1500.0 * camera_zoom`
//!   (50mm baseline at 1080 px comp width)
//!
//! EffectCraft commands & property paths used:
//! - `layer.newCamera` → create the `Main Camera` layer (50mm preset)
//! - `prop.addKey` on `transform/position`, `transform/orientation`,
//!   `transform/poi`, `cameraOptions/zoom`

use std::path::Path;

use psd_animator::{CAMERA_ZOOM_MAX, CAMERA_ZOOM_MIN};
use serde_json::{Value, json};

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftCameraProtocol, ICompositorEffectcraftSessionProtocol,
};
use crate::taxonomy_compositor_constant::{COMP_CENTER_X, COMP_CENTER_Y};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::LayerId;
use crate::utility_effectcraft_runner::{
    keyframe_scalar_params, keyframe_vec3_params, parse_effectcraft_layer_id, run_effectcraft,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that creates and animates a 3D camera in EffectCraft.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftCamera;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftCameraProtocol for CapabilitiesCompositorEffectcraftCamera {
    fn add_camera(&self, ecproj_path: &Path) -> Result<LayerId, CompositorDomainError> {
        let result = run_effectcraft(
            ecproj_path,
            &[
                "exec",
                "layer.newCamera",
                "--params",
                r#"{"name": "Main Camera", "preset": "50mm"}"#,
            ],
        )?;
        let id = parse_effectcraft_layer_id(&result).ok_or_else(|| {
            CompositorDomainError::Validation(
                "EffectCraft layer.newCamera returned no layer id".to_owned(),
            )
        })?;
        Ok(LayerId::new(id.to_string()))
    }

    fn apply_camera_keyframe(
        &self,
        ecproj_path: &Path,
        layer: crate::taxonomy_compositor_vo::LayerTarget<'_>,
        prop_path: &str,
        time_sec: f64,
        value: [f64; 3],
    ) -> Result<(), CompositorDomainError> {
        let params = json!({
            "layer": layer.to_json_value(),
            "path": prop_path,
            "time": time_sec,
            "value": [value[0], value[1], value[2]],
        });
        let params_str = params.to_string();
        run_effectcraft(
            ecproj_path,
            &["exec", "prop.addKey", "--params", &params_str],
        )?;
        Ok(())
    }

    fn apply_camera_keyframes_from_manifest(
        &self,
        ecproj_path: &Path,
        camera_layer_id: LayerId,
        manifest_path: &Path,
        fps: f64,
    ) -> Result<usize, CompositorDomainError> {
        let layer_target = match camera_layer_id.value.parse::<u64>() {
            Ok(id) => crate::taxonomy_compositor_vo::LayerTarget::Id(id),
            Err(_) => crate::taxonomy_compositor_vo::LayerTarget::Name(&camera_layer_id.value),
        };
        Self::apply_camera_keyframes_with(layer_target, manifest_path, fps, |cmd, params| {
            let params_str = params.to_string();
            run_effectcraft(ecproj_path, &["exec", cmd, "--params", &params_str])
        })
    }

    fn apply_camera_keyframes_from_manifest_session(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        manifest_path: &Path,
        fps: f64,
    ) -> Result<usize, CompositorDomainError> {
        if !manifest_path.is_file() {
            return Ok(0);
        }
        // Malformed camera manifest: degrade to a warning — a corrupt
        // manifest must not block the whole render.
        let Some(content) = std::fs::read_to_string(manifest_path).ok() else {
            tracing::warn!(
                "Failed to read camera manifest {manifest_path:?}; skipping camera keyframes"
            );
            return Ok(0);
        };
        let Ok(value) = serde_json::from_str::<Value>(&content) else {
            tracing::warn!(
                "Invalid camera manifest JSON in {manifest_path:?}; skipping camera keyframes"
            );
            return Ok(0);
        };
        let Some(entries) = value.get("camera_keyframes").and_then(Value::as_array) else {
            tracing::warn!(
                "camera_keyframes array not found in {manifest_path:?}; skipping camera keyframes"
            );
            return Ok(0);
        };
        if entries.is_empty() {
            return Ok(0);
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

        let mut applied = 0usize;
        for entry in entries {
            let frame = entry.get("frame").and_then(Value::as_u64).unwrap_or(0);
            let time = frame as f64 / fps;

            if let Some(pos) = entry.get("camera_position") {
                let val = [
                    COMP_CENTER_X + Self::read_axis(pos, "x"),
                    COMP_CENTER_Y + Self::read_axis(pos, "y"),
                    -Self::read_axis(pos, "z"),
                ];
                let params = keyframe_vec3_params(camera_layer, "transform/position", time, val);
                session.exec("prop.addKey", params)?;
                applied += 1;
            }
            if let Some(rot) = entry.get("camera_orientation") {
                // EffectCraft `transform/orientation` is an Angle vec3 of
                // degrees; manifest degrees are passed through verbatim
                // (no radians conversion, no X/Y Rotation split).
                let val = [
                    Self::read_axis(rot, "x"),
                    Self::read_axis(rot, "y"),
                    Self::read_axis(rot, "z"),
                ];
                let params = keyframe_vec3_params(camera_layer, "transform/orientation", time, val);
                session.exec("prop.addKey", params)?;
                applied += 1;
            }
            if let Some(target) = entry.get("camera_pointofinterest") {
                let val = [
                    COMP_CENTER_X + Self::read_axis(target, "x"),
                    COMP_CENTER_Y + Self::read_axis(target, "y"),
                    Self::read_axis(target, "z"),
                ];
                let params = keyframe_vec3_params(camera_layer, "transform/poi", time, val);
                session.exec("prop.addKey", params)?;
                applied += 1;
            }
            if let Some(zoom_value) = entry.get("camera_zoom").and_then(Value::as_f64) {
                // 1500.0 = 50mm baseline at 1080 px comp width.
                // Out-of-range zooms (outside the animator's
                // CAMERA_ZOOM_MIN..=CAMERA_ZOOM_MAX clamp range) warn but are
                // written verbatim — the guard never clamps or skips.
                let zoom_min = f64::from(CAMERA_ZOOM_MIN);
                let zoom_max = f64::from(CAMERA_ZOOM_MAX);
                if zoom_value < zoom_min || zoom_value > zoom_max {
                    tracing::warn!(
                        "camera_zoom {zoom_value} is outside the animator's {zoom_min}..={zoom_max} clamp range; camera framing may be off"
                    );
                }
                let params = keyframe_scalar_params(
                    camera_layer,
                    "cameraOptions/zoom",
                    time,
                    1500.0 * zoom_value,
                );
                session.exec("prop.addKey", params)?;
                applied += 1;
            }
        }

        Ok(applied)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftCamera {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Apply camera keyframes from `manifest_path` using an injectable
    /// EffectCraft command executor (CLI path).
    pub fn apply_camera_keyframes_with<F>(
        layer: crate::taxonomy_compositor_vo::LayerTarget<'_>,
        manifest_path: &Path,
        fps: f64,
        mut exec_fn: F,
    ) -> Result<usize, CompositorDomainError>
    where
        F: FnMut(&str, Value) -> Result<Value, CompositorDomainError>,
    {
        let content = std::fs::read_to_string(manifest_path).map_err(|e| {
            CompositorDomainError::Validation(format!("Failed to read camera manifest: {e}"))
        })?;
        let value: Value = serde_json::from_str(&content).map_err(|e| {
            CompositorDomainError::Validation(format!("Invalid camera manifest JSON: {e}"))
        })?;

        let entries = value
            .get("camera_keyframes")
            .and_then(Value::as_array)
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "camera_keyframes array not found in camera-manifest.json".to_owned(),
                )
            })?;

        let layer_json = layer.to_json_value();
        let mut applied = 0usize;

        for entry in entries {
            let frame = entry.get("frame").and_then(Value::as_u64).unwrap_or(0);
            let time = frame as f64 / fps;

            if let Some(pos) = entry.get("camera_position") {
                let val = [
                    COMP_CENTER_X + Self::read_axis(pos, "x"),
                    COMP_CENTER_Y + Self::read_axis(pos, "y"),
                    -Self::read_axis(pos, "z"),
                ];
                exec_fn(
                    "prop.addKey",
                    json!({
                        "layer": layer_json.clone(),
                        "path": "transform/position",
                        "time": time,
                        "value": [val[0], val[1], val[2]],
                    }),
                )?;
                applied += 1;
            }
            if let Some(rot) = entry.get("camera_orientation") {
                // Degrees passed through verbatim; omitted axes default to 0.0.
                let val = [
                    Self::read_axis(rot, "x"),
                    Self::read_axis(rot, "y"),
                    Self::read_axis(rot, "z"),
                ];
                exec_fn(
                    "prop.addKey",
                    json!({
                        "layer": layer_json.clone(),
                        "path": "transform/orientation",
                        "time": time,
                        "value": [val[0], val[1], val[2]],
                    }),
                )?;
                applied += 1;
            }
            if let Some(target) = entry.get("camera_pointofinterest") {
                let val = [
                    COMP_CENTER_X + Self::read_axis(target, "x"),
                    COMP_CENTER_Y + Self::read_axis(target, "y"),
                    Self::read_axis(target, "z"),
                ];
                exec_fn(
                    "prop.addKey",
                    json!({
                        "layer": layer_json.clone(),
                        "path": "transform/poi",
                        "time": time,
                        "value": [val[0], val[1], val[2]],
                    }),
                )?;
                applied += 1;
            }
            if let Some(zoom) = entry.get("camera_zoom").and_then(Value::as_f64) {
                let zoom_val = 1500.0 * zoom;
                exec_fn(
                    "prop.addKey",
                    json!({
                        "layer": layer_json.clone(),
                        "path": "cameraOptions/zoom",
                        "time": time,
                        "value": zoom_val,
                    }),
                )?;
                applied += 1;
            }
        }

        Ok(applied)
    }

    /// Read a scalar axis from a manifest coordinate object, defaulting to 0.0.
    fn read_axis(obj: &Value, axis: &str) -> f64 {
        obj.get(axis).and_then(Value::as_f64).unwrap_or(0.0)
    }
}
