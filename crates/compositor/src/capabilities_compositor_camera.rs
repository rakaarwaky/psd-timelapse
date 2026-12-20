//! EffectCraft camera capability.
//!
//! Creates a 3D camera in the active composition and applies camera
//! keyframes from the animator manifest.

use std::path::Path;

use crate::contract_compositor_protocol::ICompositorEffectcraftCameraProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::LayerId;
use crate::utility_effectcraft_runner::run_effectcraft;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that creates and animates a 3D camera in EffectCraft.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftCamera;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftCameraProtocol for CapabilitiesCompositorEffectcraftCamera {
    fn add_camera(&self, ecproj_path: &Path) -> Result<LayerId, CompositorDomainError> {
        let result = run_effectcraft(
            ecproj_path,
            &[
                "exec",
                "layer.newCamera",
                "--params",
                "{\"name\": \"Main Camera\", \"preset\": \"50mm\"}",
            ],
        )?;
        let id = crate::utility_effectcraft_runner::parse_effectcraft_layer_id(&result)
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "EffectCraft layer.newCamera returned no layer id".to_owned(),
                )
            })?;
        Ok(LayerId::new(id.to_string()))
    }

    fn apply_camera_keyframe(
        &self,
        ecproj_path: &Path,
        layer_id: &str,
        prop_path: &str,
        time_sec: f64,
        value: [f64; 3],
    ) -> Result<(), CompositorDomainError> {
        let params = format!(
            "{{\"layer\": {layer_id}, \"path\": \"{prop_path}\", \"time\": {time_sec}, \"value\": [{}, {}, {}]}}",
            value[0], value[1], value[2]
        );
        run_effectcraft(ecproj_path, &["exec", "prop.addKey", "--params", &params])?;
        Ok(())
    }

    fn apply_camera_keyframes_from_manifest(
        &self,
        ecproj_path: &Path,
        camera_layer_id: LayerId,
        manifest_path: &Path,
        fps: f64,
    ) -> Result<usize, CompositorDomainError> {
        let content = std::fs::read_to_string(manifest_path).map_err(|e| {
            CompositorDomainError::Validation(format!("Failed to read camera manifest: {e}"))
        })?;
        let value: serde_json::Value = serde_json::from_str(&content).map_err(|e| {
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

        let layer_id_str = camera_layer_id.value;
        let mut applied = 0usize;

        for entry in entries {
            let frame = entry.get("frame").and_then(|v| v.as_u64()).unwrap_or(0);
            let time = frame as f64 / fps;

            if let Some(pos) = entry.get("position") {
                let pos_val = 540.0 + pos.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0);
                let pos_y = 960.0 + pos.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0);
                let pos_z = -pos.get("z").and_then(|v| v.as_f64()).unwrap_or(0.0).abs();
                self.apply_camera_keyframe(
                    ecproj_path,
                    &layer_id_str,
                    "transform/position",
                    time,
                    [pos_val, pos_y, pos_z],
                )?;
            }

            if let Some(rot) = entry.get("rotation") {
                let rot_x = rot.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0)
                    * std::f64::consts::PI
                    / 180.0;
                let rot_y = rot.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0)
                    * std::f64::consts::PI
                    / 180.0;
                self.apply_camera_keyframe(
                    ecproj_path,
                    &layer_id_str,
                    "transform/orientation",
                    time,
                    [rot_x, rot_y, 0.0],
                )?;
            }

            if let Some(target) = entry.get("target") {
                let target_val = 540.0 + target.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0);
                let target_y = 960.0 + target.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0);
                let target_z = target.get("z").and_then(|v| v.as_f64()).unwrap_or(0.0);
                self.apply_camera_keyframe(
                    ecproj_path,
                    &layer_id_str,
                    "transform/poi",
                    time,
                    [target_val, target_y, target_z],
                )?;
            }

            if let Some(zoom) = entry.get("scale").and_then(|v| v.as_f64()) {
                let zoom_val = 1500.0 * zoom;
                let add_params = format!(
                    "{{\"layer\": {layer_id_str}, \"path\": \"cameraOptions/zoom\", \"time\": {time}, \"value\": {zoom_val}}}"
                );
                run_effectcraft(
                    ecproj_path,
                    &["exec", "prop.addKey", "--params", &add_params],
                )?;
            }

            applied += 1;
        }

        Ok(applied)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftCamera {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
