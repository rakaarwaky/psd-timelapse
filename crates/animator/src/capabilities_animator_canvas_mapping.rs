//! Canvas mapping capability implementation for Animator.
//!
//! Provides deterministic PSD-native-to-output-canvas transformation shared by
/// layer keyframes, brush/cursor overlays, and camera projection.
use crate::contract_animator_protocol::ICanvasMappingProtocol;
use crate::taxonomy_animator_canvas_vo::{CanvasMapping, CanvasRect};
use crate::taxonomy_animator_constant::OUTPUT_SIZE_ERROR;
use psd_shared::validate_positive_size;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Create the shared 9:16 mapping for one animator run.
#[derive(Debug, Default)]
pub struct CapabilitiesCanvasMapping;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICanvasMappingProtocol for CapabilitiesCanvasMapping {
    fn build_canvas_mapping(
        &self,
        output_size: (u32, u32),
        scene_size: (u32, u32),
        scene_origin: (u32, u32),
        document_rect: Option<CanvasRect>,
    ) -> CanvasMapping {
        let clamped_size = match validate_positive_size(
            (output_size.0 as f32, output_size.1 as f32),
            OUTPUT_SIZE_ERROR,
        ) {
            Ok(()) => output_size,
            Err(_) => (1, 1),
        };
        CanvasMapping::from_scene_bounds(clamped_size, scene_size, scene_origin, document_rect)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCanvasMapping {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
