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
        layer_id: &str,
        prop_path: &str,
        time_sec: f64,
        value: f64,
    ) -> Result<(), CompositorDomainError> {
        let params = format!(
            "{{\"layer\": {layer_id}, \"path\": \"{prop_path}\", \"time\": {time_sec}, \"value\": {value}}}"
        );
        let _ = run_effectcraft(
            ecproj_path,
            &["exec", "prop.toggleAnimation", "--params", &params],
        );
        let _ = run_effectcraft(ecproj_path, &["exec", "prop.addKey", "--params", &params])?;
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
