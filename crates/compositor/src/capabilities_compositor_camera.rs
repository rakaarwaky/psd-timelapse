//! EffectCraft camera capability.
//!
//! Business-domain camera logic (AES403: business decisions belong to
//! capabilities; AES404: utilities carry no business logic) — the key
//! mapping is pinned in FR-COMPOSITOR-EC-005 (FRD.md) and
//! `taxonomy_animator_camera_vo` docs.

use std::path::Path;

use psd_shared::taxonomy_common_constant::STAGE_CAMERA_LENS_PX;
use serde_json::{Value, json};

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftCameraProtocol, ICompositorEffectcraftSessionProtocol,
};
use crate::taxonomy_compositor_constant::{COMP_CENTER_X, COMP_CENTER_Y};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::utility_effectcraft_runner::{
    keyframe_vec3_params, linear_position_keys, parse_effectcraft_layer_id,
};
use crate::utility_effectcraft_three_d_camera::enable_three_d_camera_switches;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability that creates and animates a 3D camera in EffectCraft.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftCamera;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorEffectcraftCameraProtocol for CapabilitiesCompositorEffectcraftCamera {
    fn apply_camera_keyframes_from_manifest_session(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        manifest_path: &Path,
        fps: f64,
    ) -> Result<usize, CompositorDomainError> {
        if !manifest_path.is_file() {
            tracing::debug!("Camera manifest not found at {manifest_path:?}; no camera keyframes");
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

        // Create the 3D null object that owns the camera transform: the
        // camera is parented (linked) to the null, so only the null's
        // position (x/y/z) is animated.
        let null_res = session.exec("layer.newNull", json!({"name": "Camera Null"}))?;
        let null_layer = parse_effectcraft_layer_id(&null_res).ok_or_else(|| {
            CompositorDomainError::Validation(
                "EffectCraft layer.newNull returned no layer id".to_owned(),
            )
        })?;

        // Create the camera, then link it to the null via `layer.setParent`.
        let cam_res = session.exec(
            "layer.newCamera",
            json!({"name": "Main Camera", "preset": "50mm"}),
        )?;
        let camera_layer = parse_effectcraft_layer_id(&cam_res).ok_or_else(|| {
            CompositorDomainError::Validation(
                "EffectCraft layer.newCamera returned no layer id".to_owned(),
            )
        })?;
        // The 50mm preset uses a 1500px zoom. Double it for a 2x close-up
        // while keeping the existing camera tracking and dolly motion.
        session.exec(
            "prop.set",
            json!({"layer": camera_layer, "path": "cameraOptions/zoom", "value": STAGE_CAMERA_LENS_PX}),
        )?;
        // A centered shutter samples before frame 0. Keep the camera active
        // for those samples so EffectCraft does not use the default camera.
        session.exec(
            "layer.timing",
            json!({"layers": [camera_layer], "in": -1.0 / fps}),
        )?;
        // Link the camera to the null. The response is not parsed: the
        // link is best-effort and the null's position keyframes drive the
        // camera transform.
        session.exec(
            "layer.setParent",
            json!({"layers": [camera_layer], "parent": null_layer}),
        )?;

        // The null and the camera must participate in the 3D camera: no
        // other file may set the threeD switch directly (see
        // `utility_effectcraft_three_d_camera`).
        for layer_id in [null_layer, camera_layer] {
            enable_three_d_camera_switches(layer_id, |cmd, params| session.exec(cmd, params))?;
        }

        let mut position_times = Vec::new();
        for entry in entries {
            let frame = entry.get("frame").and_then(Value::as_u64).unwrap_or(0);
            let time = frame as f64 / fps;

            if let Some(pos) = entry.get("position") {
                let val = [
                    COMP_CENTER_X + Self::read_axis(pos, "x"),
                    COMP_CENTER_Y + Self::read_axis(pos, "y"),
                    Self::read_axis(pos, "z"),
                ];
                let params = keyframe_vec3_params(null_layer, "transform/position", time, val);
                session.exec("prop.addKey", params)?;
                position_times.push(time);
            }
        }

        let applied = position_times.len();
        if applied > 0 {
            session.exec(
                "keys.interpolation",
                linear_position_keys(null_layer, position_times),
            )?;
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

    /// Read a scalar axis from a manifest coordinate object, defaulting to 0.0.
    fn read_axis(obj: &Value, axis: &str) -> f64 {
        obj.get(axis).and_then(Value::as_f64).unwrap_or(0.0)
    }
}
