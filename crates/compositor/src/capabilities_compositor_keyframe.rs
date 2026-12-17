//! EffectCraft keyframe capability.
//!
//! Applies all animator keyframes to the target EffectCraft layers: opacity,
//! position X/Y, rotation, and scale keyframes, plus brush and drag keyframes.

use std::process::{Command, Stdio};

use crate::contract_compositor_protocol::{
    CompositorDomainError, ICompositorEffectcraftKeyframeProtocol,
};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that applies animator keyframes to EffectCraft layer properties.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftKeyframe;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftKeyframeProtocol for CapabilitiesCompositorEffectcraftKeyframe {
    fn apply_keyframe(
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
        // Toggle animation on the property (enables stopwatch if needed)
        self.run_effectcraft(&[
            "exec",
            "prop.toggleAnimation",
            "--params",
            &params,
        ])?;
        // Add the keyframe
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

impl CapabilitiesCompositorEffectcraftKeyframe {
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