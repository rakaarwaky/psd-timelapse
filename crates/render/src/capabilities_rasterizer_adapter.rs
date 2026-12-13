//! Concrete `psd_compositor::IRasterizerProtocol` adapter over the render path (§5 step 2).
//!
//! Implements `IRasterizerProtocol` over `utility_gpu_rasterizer::render_frame_gpu`.
//! MUST NOT import `psd_compositor::utility_*`.

use psd_compositor::contract_compositor_protocol::IRasterizerProtocol;
use psd_compositor::taxonomy_compositor_scene_vo::{SceneFrame, SurfaceImageResolver};

use crate::utility_gpu_rasterizer::render_frame_gpu;

// ─── Block 1: Module Declaration ───

/// `psd_compositor::IRasterizerProtocol` implementation backed by the render pipeline.
#[derive(Debug, Default)]
pub struct CapabilitiesRasterizerAdapter;

// ─── Block 2: Module Contract ───

impl IRasterizerProtocol for CapabilitiesRasterizerAdapter {
    fn rasterize(&self, scene_frame: &SceneFrame) -> Result<image::RgbaImage, String> {
        self.rasterize_with_resolver(scene_frame, None)
    }

    fn rasterize_with_resolver(
        &self,
        scene_frame: &SceneFrame,
        surface_manager: Option<&dyn SurfaceImageResolver>,
    ) -> Result<image::RgbaImage, String> {
        render_frame_gpu(scene_frame, surface_manager).map_err(|err| err.to_string())
    }
}

// ─── Block 3: Module Helpers ───

impl CapabilitiesRasterizerAdapter {
    /// Create a new GPU/render `IRasterizerProtocol` adapter.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
