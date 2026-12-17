//! EffectCraft camera capability.
//!
//! Creates a 3D camera in the active composition and applies camera
//! keyframes from the animator manifest: zoom in/out and follow-track
//! motion that mirrors a target layer's path.

use std::process::{Command, Stdio};

use crate::contract_compositor_protocol::{
    CompositorDomainError, ICompositorEffectcraftCameraProtocol,
};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that creates and animates a 3D camera in EffectCraft.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftCamera;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftCameraProtocol for CapabilitiesCompositorEffectcraftCamera {
    fn add_camera(&self) -> Result<(), CompositorDomainError> {
        self.run_effectcraft(&[
            "exec",
            "layer.newCamera",
            "--params",
            "{\"name\": \"Main Camera\", \"preset\": \"50mm\"}",
        ])?;
        Ok(())
    }

    fn apply_camera_keyframe(
        &self,
        layer_id: &str,
        prop_path: &str,
        time_sec: f64,
        value: f64,
    ) -> Result<(), CompositorDomainError> {
        let params = format!(
            "{{\"layer\": {}, \"path\": \"{}\", \"time\": {}, \"value\": {}}}",
            layer_id, prop_path, time_sec, value
        );
        self.run_effectcraft(&[
            "exec",
            "prop.toggleAnimation",
            "--params",
            &params,
        ])?;
        self.run_effectcraft(&[
            "exec",
            "prop.addKey",
            "--params",
            &params,
        ])?;
        Ok(())
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftCamera {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    fn run_effectcraft(&self, args: &[&str]) -> Result<serde_json::Value, CompositorDomainError> {
        let output = Command::new("effectcraft-cli")
            .args(args)
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .output()
            .map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "Failed to spawn effectcraft-cli: {e}"
                ))
            })?;
        if !output.status.success() {
            let stderr = String::from_utf8_lossy(&output.stderr);
            return Err(CompositorDomainError::Validation(format!(
                "effectcraft-cli failed: {stderr}"
            )));
        }
        let stdout = String::from_utf8_lossy(&output.stdout);
        serde_json::from_str(&stdout).map_err(|e| {
            CompositorDomainError::Validation(format!(
                "Failed to parse effectcraft-cli JSON output: {e}"
            ))
        })
    }
}