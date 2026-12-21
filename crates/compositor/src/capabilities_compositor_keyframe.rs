//! EffectCraft keyframe capability.
//!
//! Applies animator keyframes to EffectCraft layer properties.

use std::path::Path;

use crate::contract_compositor_protocol::ICompositorEffectcraftKeyframeProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::utility_effectcraft_runner::run_effectcraft;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that applies animator keyframes to EffectCraft layer properties.
#[derive(Debug, Default)]
pub struct CapabilitiesCompositorEffectcraftKeyframe;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICompositorEffectcraftKeyframeProtocol for CapabilitiesCompositorEffectcraftKeyframe {
    fn apply_keyframe(
        &self,
        ecproj_path: &Path,
        layer: crate::taxonomy_compositor_vo::LayerTarget<'_>,
        prop_path: &str,
        time_sec: f64,
        value: f64,
    ) -> Result<(), CompositorDomainError> {
        let params = serde_json::json!({
            "layer": layer.to_json_value(),
            "path": prop_path,
            "time": time_sec,
            "value": value,
        })
        .to_string();
        if let Err(e) = run_effectcraft(
            ecproj_path,
            &["exec", "prop.toggleAnimation", "--params", &params],
        ) {
            tracing::warn!(
                "prop.toggleAnimation failed for layer {layer:?} {prop_path} (non-fatal, continuing with prop.addKey): {e}"
            );
        }
        run_effectcraft(ecproj_path, &["exec", "prop.addKey", "--params", &params]).map_err(
            |e| {
                CompositorDomainError::Validation(format!(
                    "failed to add keyframe on layer {layer:?} {prop_path} at {time_sec}s: {e}"
                ))
            },
        )?;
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
}
