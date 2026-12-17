//! EffectCraft timeline capability.
//!
//! Applies layer timing (in/out points) to the active EffectCraft
//! composition using timing from the prepared scene so each PSD layer
//! appears only during its reveal window.

use std::path::Path;
use std::process::{Command, Stdio};

use crate::contract_compositor_protocol::ICompositorEffectcraftTimelineProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::CompositedSceneVO;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that applies layer timing to an EffectCraft composition.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftTimeline;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftTimelineProtocol for CapabilitiesCompositorEffectcraftTimeline {
    fn apply_timeline(
        &self,
        ecproj_path: &Path,
        scene: &CompositedSceneVO,
        layer_id: &str,
        start_sec: f64,
        end_sec: f64,
        total_duration: f64,
    ) -> Result<(), CompositorDomainError> {
        // Clamp out to scene total duration.
        let out = end_sec.min(scene.total_frames as f64 / scene.fps as f64);
        let params = format!("{{\"layers\": [{layer_id}], \"in\": {start_sec}, \"out\": {out}}}");
        let _ = self.run_effectcraft(ecproj_path, &["exec", "layer.timing", "--params", &params])?;
        Ok(())
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCompositorEffectcraftTimeline {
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
