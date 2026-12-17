//! Canvas mapping capability — thin adapter delegating to Animator's
//! `CapabilitiesCanvasMapping` (move-not-copy, AES305).

use crate::contract_compositor_protocol::ICanvasMappingProtocol;
use crate::taxonomy_compositor_vo::{CanvasMapping, CanvasRect};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Thin wrapper around `psd_animator::CapabilitiesCanvasMapping`.
#[derive(Debug, Default)]
pub struct CapabilitiesCanvasMapping {
    inner: psd_animator::CapabilitiesCanvasMapping,
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICanvasMappingProtocol for CapabilitiesCanvasMapping {
    fn build_canvas_mapping(
        &self,
        output_size: (u32, u32),
        scene_size: (u32, u32),
        scene_origin: (u32, u32),
        document_rect: Option<CanvasRect>,
    ) -> CanvasMapping {
        psd_animator::ICanvasMappingProtocol::build_canvas_mapping(
            &self.inner,
            output_size,
            scene_size,
            scene_origin,
            document_rect,
        )
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesCanvasMapping {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self {
            inner: psd_animator::CapabilitiesCanvasMapping::new(),
        }
    }
}
