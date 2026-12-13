//! Composition root for the Render feature.
//!
//! Mirrors `modules/renderer/src/root_renderer_container.py`.
//! Wires `CapabilitiesRenderContext`, `CapabilitiesSurfaceManager`,
//! `CapabilitiesFrameRasterizer`, `CapabilitiesVideoEncoder`,
//! `CapabilitiesRendererRunner`, `CapabilitiesRasterizerAdapter`, and
//! `psd_compositor::CapabilitiesSoftwareRasterizer` without importing any
//! `compositor::utility_*` modules (§5 step 2).

use std::sync::Arc;

use psd_compositor::capabilities_software_rasterizer::CapabilitiesSoftwareRasterizer;
use psd_compositor::contract_compositor_protocol::{IRasterizerProtocol, ISurfaceDigestProtocol};
use psd_compositor::taxonomy_compositor_constant::TEXTURE_STORE_LIMIT;

use crate::agent_renderer_orchestrator::RendererOrchestrator;
use crate::capabilities_frame_rasterizer::CapabilitiesFrameRasterizer;
use crate::capabilities_rasterizer_adapter::CapabilitiesRasterizerAdapter;
use crate::capabilities_render_context::CapabilitiesRenderContext;
use crate::capabilities_renderer_runner::CapabilitiesRendererRunner;
use crate::capabilities_surface_digest::CapabilitiesSurfaceDigest;
use crate::capabilities_surface_manager::CapabilitiesSurfaceManager;
use crate::capabilities_video_encoder::CapabilitiesVideoEncoder;
use crate::contract_renderer_aggregate::RendererAggregate;
use crate::contract_renderer_protocol::{
    IFrameRasterizerProtocol, IRenderContextProtocol, ISurfaceManagerProtocol,
    IVideoEncoderProtocol,
};
use crate::taxonomy_renderer_vo::RenderBackendKind;

/// Wired Render feature container exposing capabilities and the aggregate orchestrator.
pub struct RenderContainer {
    /// Render context capability.
    pub render_context: Arc<dyn IRenderContextProtocol>,
    /// Surface manager capability.
    pub surface_manager: Arc<dyn ISurfaceManagerProtocol>,
    /// Frame rasterizer capability.
    pub frame_rasterizer: Arc<dyn IFrameRasterizerProtocol>,
    /// Video encoder capability.
    pub video_encoder: Arc<dyn IVideoEncoderProtocol>,
    /// Selected `IRasterizerProtocol` (GPU render adapter or CPU software fallback).
    pub rasterizer_protocol: Arc<dyn IRasterizerProtocol>,
    /// Surface digest invalidation protocol (§5 step 4).
    pub surface_digest: Arc<dyn ISurfaceDigestProtocol>,
    /// Concrete `RendererAggregate` orchestrator.
    pub orchestrator: Arc<RendererOrchestrator>,
}

impl Default for RenderContainer {
    fn default() -> Self {
        Self::new("ffmpeg", None)
    }
}

impl RenderContainer {
    /// Construct a `RenderContainer` using automatic backend probing.
    #[must_use]
    pub fn auto() -> Self {
        Self::default()
    }

    /// Construct a `RenderContainer` with an explicit optional `RenderBackendKind`.
    #[must_use]
    pub fn with_backend(backend: Option<RenderBackendKind>) -> Self {
        let label = match backend {
            Some(RenderBackendKind::Cpu) => Some("cpu"),
            Some(RenderBackendKind::Gpu) => Some("gpu"),
            None => None,
        };
        Self::new("ffmpeg", label)
    }

    /// Construct a new `RenderContainer` with optional backend override (`"cpu"`, `"gpu"`, `"auto"`, or `None`).
    #[must_use]
    pub fn new(ffmpeg_path: impl Into<String>, raster_backend: Option<&str>) -> Self {
        let render_context = Arc::new(CapabilitiesRenderContext::new());
        let surface_manager = Arc::new(CapabilitiesSurfaceManager::new(TEXTURE_STORE_LIMIT));

        let use_gpu = match raster_backend
            .map(|s| s.trim().to_ascii_lowercase())
            .as_deref()
        {
            Some("cpu") => false,
            Some("gpu") => true,
            Some("auto") | None => render_context.probe_backend() == RenderBackendKind::Gpu,
            Some(other) => {
                tracing::warn!(
                    raster_backend = %other,
                    "Unrecognized raster_backend; falling back to auto probe"
                );
                render_context.probe_backend() == RenderBackendKind::Gpu
            }
        };

        let frame_rasterizer = Arc::new(CapabilitiesFrameRasterizer::new(
            Some(surface_manager.clone()),
            use_gpu,
        ));
        let video_encoder = Arc::new(CapabilitiesVideoEncoder::new(ffmpeg_path));

        let runner = Arc::new(CapabilitiesRendererRunner::new(
            render_context.clone(),
            surface_manager.clone(),
            frame_rasterizer.clone(),
            video_encoder.clone(),
        ));

        let rasterizer_protocol: Arc<dyn IRasterizerProtocol> = if use_gpu {
            Arc::new(CapabilitiesRasterizerAdapter::new())
        } else {
            Arc::new(CapabilitiesSoftwareRasterizer::new())
        };

        let orchestrator = Arc::new(RendererOrchestrator::new(
            runner.clone(),
            render_context.clone(),
            surface_manager.clone(),
            frame_rasterizer.clone(),
            video_encoder.clone(),
        ));

        Self {
            render_context,
            surface_manager,
            frame_rasterizer,
            video_encoder,
            rasterizer_protocol,
            surface_digest: Arc::new(CapabilitiesSurfaceDigest::new()),
            orchestrator,
        }
    }

    /// Return the `RendererAggregate` trait object.
    #[must_use]
    pub fn aggregate(&self) -> Arc<dyn RendererAggregate> {
        self.orchestrator.clone()
    }
}

/// Build the Render feature `RendererOrchestrator` with default settings.
#[must_use]
pub fn build_renderer_orchestrator(raster_backend: Option<&str>) -> Arc<RendererOrchestrator> {
    RenderContainer::new("ffmpeg", raster_backend).orchestrator
}
