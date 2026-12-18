//! Public aggregate contract for the Render pipeline (AES402).
//!
//! Mirrors `modules/renderer/src/contract_renderer_aggregate.py`.
//! Exposes a single `execute` entry point over the Render feature.

use std::sync::Arc;

use crate::contract_renderer_protocol::{
    IFrameRasterizerProtocol, IRenderContextProtocol, ISurfaceManagerProtocol,
    IVideoEncoderProtocol,
};
use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_vo::{RendererRequestVO, RendererResponseVO};

/// Wiring bundle of every collaborator one Renderer aggregate needs.
#[derive(Clone)]
pub struct RendererDependencies {
    /// Render context capability.
    pub render_context: Arc<dyn IRenderContextProtocol>,
    /// Surface manager capability.
    pub surface_manager: Arc<dyn ISurfaceManagerProtocol>,
    /// Frame rasterizer capability.
    pub frame_rasterizer: Arc<dyn IFrameRasterizerProtocol>,
    /// Video encoder capability.
    pub video_encoder: Arc<dyn IVideoEncoderProtocol>,
}

/// Single entry point over the Render feature (AES402).
pub trait RendererAggregate: Send + Sync {
    /// Run one requested Renderer verb and return its response envelope.
    ///
    /// # Errors
    ///
    /// Returns `RendererError` when the requested operation fails or is invalid.
    fn execute(&self, request: RendererRequestVO) -> Result<RendererResponseVO, RendererError>;
}
