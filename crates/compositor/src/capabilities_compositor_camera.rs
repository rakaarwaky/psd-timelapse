//! EffectCraft camera capability.
//!
//! Creates a 3D camera in the active composition and applies camera
//! keyframes from the animator manifest.

use std::path::Path;
use std::process::{Command, Stdio};

use crate::contract_compositor_protocol::ICompositorEffectcraftCameraProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::LayerId;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that creates and animates a 3D camera in EffectCraft.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftCamera;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftCameraProtocol for CapabilitiesCompositorEffectcraftCamera {
    fn add_camera(&self, ecproj_path: &Path) -> Result<LayerId, CompositorDomainError> {
        let result = self.run_effectcraft(
            ecproj_path,
            &[
                "exec",
                "layer.newCamera",
                "--params",
                "{\"name\": \"Main Camera\", \"preset\": \"50mm\"}",
            ],
        )?;
        let id = result.get("id").and_then(|v| v.as_u64()).ok_or_else(|| {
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
            "{{\"layer\": {layer_id}, \"path\": \"{prop_path}\", \"time\": {time_sec}, \"value\": [{},{},{}]}}",
            value[0], value[1], value[2]
        );
        let _ = self.run_effectcraft(
            ecproj_path,
            &["exec", "prop.toggleAnimation", "--params", &params],
        );
        self.run_effectcraft(ecproj_path, &["exec", "prop.addKey", "--params", &params])?;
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
                let pos_val = pos.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0);
                let pos_y = pos.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0);
                let pos_z = pos.get("z").and_then(|v| v.as_f64()).unwrap_or(0.0);
                self.apply_camera_keyframe(
                    ecproj_path,
                    &layer_id_str,
                    "transform/position",
                    time,
                    [pos_val, pos_y, pos_z],
                )?;
            }

            if let Some(rot) = entry.get("rotation") {
                let rot_x = rot
                    .get("x")
                    .and_then(|v| v.as_f64())
                    .unwrap_or(0.0)
                    * std::f64::consts::PI
                    / 180.0;
                let rot_y = rot
                    .get("y")
                    .and_then(|v| v.as_f64())
                    .unwrap_or(0.0)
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
                let target_val = target.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0);
                let target_y = target.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0);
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
                self.apply_camera_keyframe(
                    ecproj_path,
                    &layer_id_str,
                    "transform/scale",
                    time,
                    [zoom, zoom, zoom],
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

    fn run_effectcraft(
        &self,
        ecproj_path: &Path,
        args: &[&str],
    ) -> Result<serde_json::Value, CompositorDomainError> {
        let mut cmd = Command::new("effectcraft-cli");
        cmd.arg("--project").arg(ecproj_path);
        cmd.args(args);
        if args.first().copied() == Some("exec") {
            cmd.arg("--save-as").arg(ecproj_path);
        }
        let output = cmd
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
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
}
