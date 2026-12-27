//! EffectCraft camera capability.
//!
//! Business-domain camera logic (AES403: business decisions belong to
//! capabilities; AES404: utilities carry no business logic) — the key
//! mapping is pinned in FR-COMPOSITOR-EC-005 (FRD.md) and
//! `taxonomy_animator_camera_vo` docs.

use std::path::Path;

use psd_animator::{CAMERA_ZOOM_MAX, CAMERA_ZOOM_MIN};
use serde_json::{Value, json};

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftCameraProtocol, ICompositorEffectcraftSessionProtocol,
};
use crate::taxonomy_compositor_constant::{COMP_CENTER_X, COMP_CENTER_Y};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::utility_effectcraft_runner::{
    keyframe_scalar_params, keyframe_vec3_params, parse_effectcraft_layer_id,
};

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
                // 1500.0 = 50mm baseline at 1080 px comp width; out-of-range
                // zooms (outside CAMERA_ZOOM_MIN..=CAMERA_ZOOM_MAX) warn but
                // write the keyframe verbatim.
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

    /// Read a scalar axis from a manifest coordinate object, defaulting to 0.0.
    fn read_axis(obj: &Value, axis: &str) -> f64 {
        obj.get(axis).and_then(Value::as_f64).unwrap_or(0.0)
    }
}
