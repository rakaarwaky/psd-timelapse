//! EffectCraft timeline capability.
//!
//! Shifts layers on the EffectCraft timeline so each layer appears at the
//! frame its animation begins and stays visible until the composition ends.

use std::process::{Command, Stdio};

use crate::contract_compositor_protocol::ICompositorEffectcraftTimelineProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that sets layer timeline in/out points in EffectCraft.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftTimeline;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftTimelineProtocol for CapabilitiesCompositorEffectcraftTimeline {
    fn apply_timeline(
        &self,
        layer_id: &str,
        start_sec: f64,
        end_sec: f64,
        total_duration: f64,
    ) -> Result<(), CompositorDomainError> {
        let effective_end = if end_sec > total_duration {
            total_duration
        } else {
            end_sec
        };
        let params = format!("{{\"layers\": [{layer_id}], \"in\": {start_sec}, \"out\": {effective_end}}}");
        self.run_effectcraft(&["exec", "layer.timing", "--params", &params])?;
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

    fn run_effectcraft(&self, args: &[&str]) -> Result<serde_json::Value, CompositorDomainError> {
        let output = Command::new("effectcraft-cli")
            .args(args)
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
        if stdout.trim().is_empty() {
            return Ok(serde_json::Value::Null);
        }
        serde_json::from_str(&stdout).map_err(|e| {
            CompositorDomainError::Validation(format!(
                "Failed to parse effectcraft-cli JSON output: {e}"
            ))
        })
    }
}