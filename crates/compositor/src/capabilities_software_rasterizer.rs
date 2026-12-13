//! CPU `IRasterizerProtocol` implementation (§5 step 2).
//!
//! A `compositor` capability that wraps `utility_software_rasterizer::render_scene_software`
//! behind the `IRasterizerProtocol` seam. `render`'s GPU adapter drops the
//! `render_scene_software` import and implements `compositor::IRasterizerProtocol`
//! over the GPU path; `debug` reaches the CPU rasterizer through the compositor
//! aggregate that carries this implementation.

use crate::contract_compositor_protocol::IRasterizerProtocol;
use crate::taxonomy_compositor_scene_vo::{SceneFrame, SurfaceImageResolver};
use crate::utility_software_rasterizer;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// CPU software rasterizer implementing `IRasterizerProtocol` (§5 step 2).
#[derive(Debug, Default, Clone, Copy)]
pub struct CapabilitiesSoftwareRasterizer;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl IRasterizerProtocol for CapabilitiesSoftwareRasterizer {
    fn rasterize(&self, scene_frame: &SceneFrame) -> Result<image::RgbaImage, String> {
        Ok(utility_software_rasterizer::render_scene_software(
            scene_frame,
            None,
        ))
    }

    fn rasterize_with_resolver(
        &self,
        scene_frame: &SceneFrame,
        surface_manager: Option<&dyn SurfaceImageResolver>,
    ) -> Result<image::RgbaImage, String> {
        Ok(utility_software_rasterizer::render_scene_software(
            scene_frame,
            surface_manager,
        ))
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesSoftwareRasterizer {
    /// Construct a new CPU rasterizer capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
