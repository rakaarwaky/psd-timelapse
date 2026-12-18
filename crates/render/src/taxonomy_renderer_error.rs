//! Domain error types for the Render feature.
//!
//! Mirrors `modules/renderer/src/taxonomy_renderer_error.py`.

use thiserror::Error;

use crate::taxonomy_renderer_constant::DEFAULT_ENCODE_TIMEOUT_SECONDS;

/// Unified error envelope for all Render domain operations.
#[derive(Debug, Error)]
pub enum RendererError {
    /// GPU device, adapter, or wgpu pipeline initialization failed.
    #[error("GPU initialization error: {0}")]
    GpuInitialization(String),

    /// Binding or releasing a compute session failed.
    #[error("GPU context bind error: {0}")]
    GpuContextBind(String),

    /// Frame rasterization failed.
    #[error("Rasterization error: {0}")]
    Rasterization(String),

    /// Video encoding, YUV conversion, or MP4 muxing failed.
    #[error("Video encoding error: {0}")]
    VideoEncoding(String),

    /// An unsupported or unavailable video codec was requested.
    #[error("Codec selection error: {0}")]
    CodecSelection(String),

    /// Surface caching, retrieval, or eviction failed.
    #[error("Surface management error: {0}")]
    SurfaceManagement(String),

    /// Rendering was cancelled at a frame boundary.
    #[error("Render cancelled: {0}")]
    Cancelled(String),

    /// Invalid input parameters or state transition.
    #[error("Validation error: {0}")]
    Validation(String),

    /// Underlying I/O error.
    #[error("I/O error: {0}")]
    Io(#[from] std::io::Error),

    /// Underlying image decode/encode error.
    #[error("Image error: {0}")]
    Image(#[from] image::ImageError),
}

impl RendererError {
    /// Default encode timeout in seconds associated with timeout errors.
    #[must_use]
    pub const fn default_encode_timeout_secs() -> u64 {
        DEFAULT_ENCODE_TIMEOUT_SECONDS
    }
}
