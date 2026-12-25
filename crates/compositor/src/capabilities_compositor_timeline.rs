//! EffectCraft timeline capability.
//!
//! Applies layer timing (in/out points) to the active EffectCraft
//! composition using per-layer start/end seconds so each PSD layer
//! appears only during its reveal window.

use std::path::Path;

use crate::contract_compositor_protocol::ICompositorEffectcraftTimelineProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::utility_effectcraft_runner::run_effectcraft;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that applies layer timing to an EffectCraft composition.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftTimeline;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftTimelineProtocol for CapabilitiesCompositorEffectcraftTimeline {
    fn apply_timeline(
        &self,
        ecproj_path: &Path,
        layer: crate::taxonomy_compositor_vo::LayerTarget<'_>,
        start_sec: f64,
        end_sec: f64,
        total_duration: f64,
    ) -> Result<(), CompositorDomainError> {
        let out = end_sec.min(total_duration);
        let params = serde_json::json!({
            "layers": [layer.to_json_value()],
            "in": start_sec,
            "out": out,
            "start": 0.0,
        })
        .to_string();
        run_effectcraft(ecproj_path, &["exec", "layer.timing", "--params", &params])?;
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
}
