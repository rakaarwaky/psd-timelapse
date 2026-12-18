//! Contract protocols for the Render feature.
//!
//! Mirrors `modules/renderer/src/contract_renderer_protocol.py`.
//! `IRendererProtocol` is the capability seam for `RendererAggregate`; the
//! remaining four protocols are the per-capability seams injected into
//! `RendererOrchestrator`.

use std::path::Path;
use std::sync::Arc;

use psd_compositor::taxonomy_compositor_scene_vo::{SceneFrame, SceneLayer};
use psd_shared::taxonomy_common_vo::{FilePath, FrameCount};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PsdToMp4Config};

use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_vo::{
    EncoderProgressVO, FrameBufferBytesVO, RecordingParams, RenderBackendKind,
    RenderDeviceConfigVO, RenderResultVO, RenderSessionVO, SurfaceHandleVO,
};

/// Contract for rasterizing one `SceneFrame` into raw RGBA bytes.
pub trait IFrameRasterizerProtocol: Send + Sync {
    /// Draw every visible plane and read back raw RGBA pixels.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::Rasterization` on internal rasterizer failure.
    fn rasterize(&self, scene_frame: &SceneFrame) -> Result<FrameBufferBytesVO, RendererError>;

    /// Rasterize a shutter group of sub-samples sequentially or batched.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::Rasterization` if any frame fails to rasterize.
    fn rasterize_batch(
        &self,
        scene_frames: &[SceneFrame],
    ) -> Result<Vec<FrameBufferBytesVO>, RendererError>;

    /// Rasterize one interpolated shutter sub-sample between two frames.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::Rasterization` if interpolation or rasterization fails.
    fn rasterize_interp(
        &self,
        start_frame: &SceneFrame,
        end_frame: &SceneFrame,
        progress: f32,
    ) -> Result<FrameBufferBytesVO, RendererError>;

    /// Rasterize a shutter group and return the single linear-light accumulated frame.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::Rasterization` when samples/weights mismatch or rasterize fails.
    fn rasterize_batch_accumulated(
        &self,
        scene_frames: &[SceneFrame],
        weights: &[f32],
    ) -> Result<FrameBufferBytesVO, RendererError>;

    /// Release per-session raster resources deterministically.
    fn release(&self);
}

/// Contract for initializing and releasing the graphics compute context.
pub trait IRenderContextProtocol: Send + Sync {
    /// Report the compute backend this environment resolves to.
    fn probe_backend(&self) -> RenderBackendKind;

    /// Bind one compute session for the requested output configuration.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::GpuContextBind` if session acquisition fails.
    fn acquire_session(
        &self,
        config: RenderDeviceConfigVO,
    ) -> Result<RenderSessionVO, RendererError>;

    /// Release the active compute session and its GPU resources.
    fn release_session(&self);
}

/// Per-stage verbs the Renderer aggregate dispatches onto.
pub trait IRendererProtocol: Send + Sync {
    /// Return whether one video pipeline is currently executing.
    fn active(&self) -> bool;

    /// Register a progress callback for rasterization and encoding events.
    fn set_progress_callback(&self, callback: Arc<dyn Fn(PipelineProgress) + Send + Sync>);

    /// Request cancellation at the next safe sequential frame boundary.
    fn cancel(&self);

    /// Rasterize the scene stream and encode one sequential MP4 output.
    ///
    /// # Errors
    ///
    /// Returns `RendererError` on validation, rasterization, encoding, or cancellation failure.
    fn render_video(
        &self,
        frames: &mut dyn Iterator<Item = SceneFrame>,
        total_frames: usize,
        fps: f32,
        output_path: &Path,
        config: Option<&PsdToMp4Config>,
        progress_callback: Option<Arc<dyn Fn(PipelineProgress) + Send + Sync>>,
    ) -> Result<RenderResultVO, RendererError>;
}

/// Contract for texture/surface allocation, lookup, and LRU caching.
pub trait ISurfaceManagerProtocol: Send + Sync {
    /// Resolve one layer into RGBA pixels from inline data, cache, or path.
    fn resolve_layer_image(&self, layer: &SceneLayer) -> image::RgbaImage;

    /// Return the cached surface identity for one layer.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::SurfaceManagement` if the handle metadata is invalid.
    fn surface_handle(&self, layer: &SceneLayer) -> Result<SurfaceHandleVO, RendererError>;

    /// Evict every cached surface and release backend resources.
    fn release(&self);
}

/// Contract for one sequential video recording session (`craft-video` / `craft-media` or fallback).
pub trait IVideoEncoderProtocol: Send + Sync {
    /// Initialize the encoder and output container for one video.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::VideoEncoding` if initialization fails.
    fn start_recording(&self, request: &RecordingParams) -> Result<(), RendererError>;

    /// Encode one raw RGBA frame into the active recording session.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::VideoEncoding` if no session is active or encoding fails.
    fn add_frame(&self, raw_bytes: &[u8]) -> Result<(), RendererError>;

    /// Finalize encoding, flush delayed frames, and return the written path.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::VideoEncoding` if finalization or muxing fails.
    fn save(&self) -> Result<FilePath, RendererError>;

    /// Abort the active recording and remove any partial output file or directory.
    fn cancel(&self);

    /// Return recording progress metrics for observability.
    fn get_progress(&self) -> EncoderProgressVO;

    /// Return the number of frames written so far.
    fn frame_count(&self) -> FrameCount;
}
