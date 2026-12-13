//! Consolidated taxonomy value objects and pure matrix/pixel helpers for Render.
//!
//! Mirrors `modules/renderer/src/taxonomy_renderer_vo.py`.
//! Re-exports `InteractionSpriteVO` from `psd_compositor` per §5 step 4.

use std::collections::HashMap;
use std::path::{Path, PathBuf};
use std::sync::{LazyLock, Mutex};

use lru::LruCache;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

use psd_compositor::taxonomy_compositor_constant::TEXTURE_STORE_MAX_BYTES;
pub use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SurfaceImageResolver,
};
pub use psd_compositor::taxonomy_compositor_vo::InteractionSpriteVO;
pub use psd_compositor::taxonomy_compositor_warp_vo::Mat4;
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PsdToMp4Config};

use crate::taxonomy_renderer_constant::{
    DEFAULT_PIXEL_FORMAT, FALLBACK_CRF, FALLBACK_PRESET, RENDER_TEXTURE_CACHE_LIMIT,
};
use crate::taxonomy_renderer_error::RendererError;

/// Resolved compute device class for one render session.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub enum RenderBackendKind {
    /// Hardware or wgpu GPU backend.
    Gpu,
    /// CPU software fallback backend.
    Cpu,
}

/// Requested compute configuration for one render run.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct RenderDeviceConfigVO {
    /// Output frame width in pixels.
    pub width: usize,
    /// Output frame height in pixels.
    pub height: usize,
}

impl Default for RenderDeviceConfigVO {
    fn default() -> Self {
        Self {
            width: 1080,
            height: 1920,
        }
    }
}

impl RenderDeviceConfigVO {
    /// Construct a validated `RenderDeviceConfigVO`.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::Validation` when width or height is zero.
    pub fn new(width: usize, height: usize) -> Result<Self, RendererError> {
        if width == 0 || height == 0 {
            return Err(RendererError::Validation(
                "Render device output dimensions must be positive".to_owned(),
            ));
        }
        Ok(Self { width, height })
    }
}

/// One bound graphics compute context descriptor.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct RenderContextVO {
    /// Resolved backend kind.
    pub backend: RenderBackendKind,
    /// Output width in pixels.
    pub width: usize,
    /// Output height in pixels.
    pub height: usize,
}

/// Active render session state shared by rasterization passes.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct RenderSessionVO {
    /// Bound context descriptor.
    pub context: RenderContextVO,
    /// Whether the session is currently active.
    pub active: bool,
}

/// Identity of one cached texture surface managed by the surface manager.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct SurfaceHandleVO {
    /// Canonical cache key.
    pub key: String,
    /// Surface width in pixels.
    pub width: usize,
    /// Surface height in pixels.
    pub height: usize,
    /// Whether the surface was served from cache.
    pub cached: bool,
}

impl SurfaceHandleVO {
    /// Construct a validated `SurfaceHandleVO`.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::Validation` when `key` is blank or dimensions are zero.
    pub fn new(
        key: impl Into<String>,
        width: usize,
        height: usize,
        cached: bool,
    ) -> Result<Self, RendererError> {
        let key = key.into();
        if key.trim().is_empty() {
            return Err(RendererError::Validation(
                "Surface handle key must not be empty".to_owned(),
            ));
        }
        if width == 0 || height == 0 {
            return Err(RendererError::Validation(
                "Surface handle dimensions must be positive".to_owned(),
            ));
        }
        Ok(Self {
            key,
            width,
            height,
            cached,
        })
    }
}

/// Raw RGBA readback bytes for one rasterized frame.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct FrameBufferBytesVO {
    /// Tightly packed RGBA8 pixel data (`width * height * 4` bytes).
    pub data: Vec<u8>,
    /// Frame width in pixels.
    pub width: usize,
    /// Frame height in pixels.
    pub height: usize,
    /// Zero-based frame index.
    pub frame_index: usize,
}

impl FrameBufferBytesVO {
    /// Construct a validated `FrameBufferBytesVO`.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::Rasterization` when byte length mismatches `width * height * 4`.
    pub fn new(
        data: Vec<u8>,
        width: usize,
        height: usize,
        frame_index: usize,
    ) -> Result<Self, RendererError> {
        let expected = width.saturating_mul(height).saturating_mul(4);
        if data.len() != expected {
            return Err(RendererError::Rasterization(format!(
                "Frame buffer byte length {} must match {}x{}x4 ({expected}) RGBA bytes",
                data.len(),
                width,
                height
            )));
        }
        Ok(Self {
            data,
            width,
            height,
            frame_index,
        })
    }
}

/// Artifacts emitted by one completed renderer run.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct RenderResultVO {
    /// Path to the written MP4 file or PNG sequence directory.
    pub video_path: PathBuf,
    /// Total frames encoded.
    pub total_frames: usize,
    /// Output frame rate.
    pub fps: f32,
    /// Whether the output is a PNG sequence directory.
    pub png_sequence: bool,
}

/// Request verbs the Renderer aggregate dispatches on (AES402).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum RendererOperationVO {
    /// Rasterize a `SceneFrame` stream and encode an MP4 or PNG sequence.
    RenderVideo,
    /// Register a progress callback.
    SetProgressCallback,
    /// Request cancellation at the next safe frame boundary.
    Cancel,
    /// Query whether a render run is currently active.
    GetActive,
}

/// Progress callback handle used in `RendererRequestVO`.
pub type RendererProgressCallback = std::sync::Arc<dyn Fn(PipelineProgress) + Send + Sync>;

/// One requested Renderer verb and its operands.
pub struct RendererRequestVO {
    /// Requested operation.
    pub operation: RendererOperationVO,
    /// Scene frames to render (for `RenderVideo`).
    pub frames: Option<Vec<SceneFrame>>,
    /// Declared total frame count (for `RenderVideo`).
    pub total_frames: usize,
    /// Output frame rate (for `RenderVideo`).
    pub fps: f32,
    /// Output MP4 path or PNG sequence directory (for `RenderVideo`).
    pub output_path: Option<PathBuf>,
    /// Pipeline configuration override.
    pub config: Option<PsdToMp4Config>,
    /// Optional progress callback.
    pub progress_callback: Option<RendererProgressCallback>,
}

impl Default for RendererRequestVO {
    fn default() -> Self {
        Self {
            operation: RendererOperationVO::RenderVideo,
            frames: None,
            total_frames: 0,
            fps: 30.0,
            output_path: None,
            config: None,
            progress_callback: None,
        }
    }
}

/// Envelope wrapping the concrete value each Renderer verb returns.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct RendererResponseVO {
    /// Executed operation.
    pub operation: RendererOperationVO,
    /// Completed render result (for `RenderVideo`).
    pub result: Option<RenderResultVO>,
    /// Whether the renderer is active after the operation.
    pub active: bool,
}

/// Video aspect ratio expressed as a `width:height` label.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct AspectRatio {
    /// Aspect ratio string (default `"9:16"`).
    pub value: String,
}

impl Default for AspectRatio {
    fn default() -> Self {
        Self {
            value: "9:16".to_owned(),
        }
    }
}

impl AspectRatio {
    /// Construct a validated `AspectRatio`.
    ///
    /// # Errors
    ///
    /// Returns `RendererError::Validation` when `value` is blank.
    pub fn new(value: impl Into<String>) -> Result<Self, RendererError> {
        let value = value.into();
        if value.trim().is_empty() {
            return Err(RendererError::Validation(
                "aspect ratio is required".to_owned(),
            ));
        }
        Ok(Self { value })
    }
}

/// Configuration for video encoding.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct EncodingConfig {
    /// Requested codec identifier (e.g. `"libx264"`).
    pub codec: String,
    /// Constant rate factor (0–51).
    pub crf: u8,
    /// Encoder speed/quality preset.
    pub preset: String,
    /// Output pixel format (e.g. `"yuv420p"`).
    pub pixel_format: String,
}

impl Default for EncodingConfig {
    fn default() -> Self {
        Self {
            codec: "libx264".to_owned(),
            crf: FALLBACK_CRF,
            preset: FALLBACK_PRESET.to_owned(),
            pixel_format: DEFAULT_PIXEL_FORMAT.to_owned(),
        }
    }
}

/// Observability snapshot returned by `IVideoEncoderProtocol::get_progress`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct EncoderProgressVO {
    /// Frames written so far.
    pub frame_count: usize,
    /// Encoded duration in seconds.
    pub duration: f64,
    /// Output frame rate.
    pub fps: f32,
    /// Normalized output `(width, height)`.
    pub size: (usize, usize),
    /// Resolved codec name.
    pub codec: String,
    /// Output file or directory path.
    pub output_path: String,
    /// Whether a recording session is active.
    pub is_recording: bool,
    /// Optional target frame count.
    pub target_frames: Option<usize>,
    /// Optional completion percentage `[0.0, 100.0]`.
    pub progress_percent: Option<f64>,
    /// Lifecycle status label (e.g. `"started"`, `"encoding"`, `"completed"`).
    pub status: String,
}

/// Progress callback invoked by the video encoder.
pub type EncoderProgressCallback = std::sync::Arc<dyn Fn(EncoderProgressVO) + Send + Sync>;

/// Bundle of recording options passed to `IVideoEncoderProtocol::start_recording`.
#[derive(Clone)]
pub struct RecordingParams {
    /// Target output file or PNG sequence directory.
    pub output_path: FilePath,
    /// Requested output dimensions `(width, height)`.
    pub size: (usize, usize),
    /// Target frame rate.
    pub fps: f32,
    /// Requested codec name.
    pub codec: String,
    /// Constant rate factor.
    pub crf: u8,
    /// Encoder preset.
    pub preset: String,
    /// Optional encoder progress callback.
    pub progress_callback: Option<EncoderProgressCallback>,
    /// Optional declared total frame count.
    pub target_frames: Option<usize>,
    /// Optional aspect ratio metadata.
    pub aspect_ratio: Option<AspectRatio>,
    /// Optional explicit encoding configuration.
    pub config: Option<EncodingConfig>,
    /// Whether to write RGBA `frame_XXXXXX.png` files instead of MP4.
    pub png_sequence: bool,
}

impl RecordingParams {
    /// Construct recording parameters with sensible defaults.
    #[must_use]
    pub fn new(output_path: FilePath, size: (usize, usize), fps: f32) -> Self {
        Self {
            output_path,
            size,
            fps,
            codec: "libx264".to_owned(),
            crf: FALLBACK_CRF,
            preset: FALLBACK_PRESET.to_owned(),
            progress_callback: None,
            target_frames: None,
            aspect_ratio: Some(AspectRatio::default()),
            config: None,
            png_sequence: false,
        }
    }
}

// ── Matrix & pixel helpers ───────────────────────────────────────────────────

/// Multiply two 4x4 row-major matrices.
#[must_use]
pub fn mat4_mul(a: &Mat4, b: &Mat4) -> Mat4 {
    let mut out = [[0.0f32; 4]; 4];
    for r in 0..4 {
        for c in 0..4 {
            out[r][c] =
                a[r][0] * b[0][c] + a[r][1] * b[1][c] + a[r][2] * b[2][c] + a[r][3] * b[3][c];
        }
    }
    out
}

/// Build a 4x4 view matrix for `camera`.
#[must_use]
pub fn look_at_mat4(camera: &CameraState) -> Mat4 {
    psd_compositor::taxonomy_compositor_warp_vo::look_at(camera)
}

/// Build a 4x4 perspective projection matrix for `camera` and `output_size`.
#[must_use]
pub fn perspective_mat4(camera: &CameraState, output_size: (usize, usize)) -> Mat4 {
    psd_compositor::taxonomy_compositor_warp_vo::perspective(camera, output_size)
}

/// Build a 4x4 translation matrix.
#[must_use]
pub fn translation_mat4(x: f32, y: f32, z: f32) -> Mat4 {
    [
        [1.0, 0.0, 0.0, x],
        [0.0, 1.0, 0.0, y],
        [0.0, 0.0, 1.0, z],
        [0.0, 0.0, 0.0, 1.0],
    ]
}

/// Build a 4x4 non-uniform scale matrix.
#[must_use]
pub fn scale_mat4(sx: f32, sy: f32, sz: f32) -> Mat4 {
    [
        [sx, 0.0, 0.0, 0.0],
        [0.0, sy, 0.0, 0.0],
        [0.0, 0.0, sz, 0.0],
        [0.0, 0.0, 0.0, 1.0],
    ]
}

/// Build the `translation * rotation * scale` model matrix for one `SceneLayer`.
#[must_use]
pub fn layer_model_matrix_mat4(layer: &SceneLayer, width_px: u32, height_px: u32) -> Mat4 {
    psd_compositor::taxonomy_compositor_warp_vo::layer_model_matrix(
        layer,
        width_px as f32,
        height_px as f32,
    )
}

/// Element-wise linear interpolation of two 4x4 matrices.
#[must_use]
pub fn lerp_model_matrix_mat4(a: &Mat4, b: &Mat4, t: f32) -> Mat4 {
    let mut out = [[0.0f32; 4]; 4];
    let inv = 1.0 - t;
    for r in 0..4 {
        for c in 0..4 {
            out[r][c] = a[r][c] * inv + b[r][c] * t;
        }
    }
    out
}

/// Return a transparent 1x1 placeholder RGBA image used for missing/corrupt textures.
#[must_use]
pub fn blank_texture() -> image::RgbaImage {
    image::RgbaImage::from_pixel(1, 1, image::Rgba([0, 0, 0, 0]))
}

struct PathPixelEntry {
    image: image::RgbaImage,
    bytes: usize,
}

struct PathPixelCache {
    entries: LruCache<String, PathPixelEntry>,
    total_bytes: usize,
}

impl PathPixelCache {
    fn new(limit: usize) -> Self {
        let cap = std::num::NonZeroUsize::new(limit.max(1)).unwrap_or(std::num::NonZeroUsize::MIN);
        Self {
            entries: LruCache::new(cap),
            total_bytes: 0,
        }
    }

    fn get(&mut self, key: &str) -> Option<image::RgbaImage> {
        self.entries.get(key).map(|entry| entry.image.clone())
    }

    fn insert(&mut self, key: String, image: image::RgbaImage) {
        let bytes = image.as_raw().len();
        if bytes > TEXTURE_STORE_MAX_BYTES {
            return;
        }
        if let Some(prev) = self.entries.pop(&key) {
            self.total_bytes = self.total_bytes.saturating_sub(prev.bytes);
        }
        while self.total_bytes.saturating_add(bytes) > TEXTURE_STORE_MAX_BYTES {
            if let Some((_, evicted)) = self.entries.pop_lru() {
                self.total_bytes = self.total_bytes.saturating_sub(evicted.bytes);
            } else {
                break;
            }
        }
        if self.entries.len() == self.entries.cap().get()
            && let Some((_, evicted)) = self.entries.pop_lru()
        {
            self.total_bytes = self.total_bytes.saturating_sub(evicted.bytes);
        }
        self.total_bytes = self.total_bytes.saturating_add(bytes);
        self.entries.put(key, PathPixelEntry { image, bytes });
    }
}

static PATH_PIXEL_CACHE: LazyLock<Mutex<PathPixelCache>> =
    LazyLock::new(|| Mutex::new(PathPixelCache::new(RENDER_TEXTURE_CACHE_LIMIT)));

type DigestMemoMap = HashMap<(u32, u32, usize), String>;

static DIGEST_MEMO: LazyLock<Mutex<DigestMemoMap>> = LazyLock::new(|| Mutex::new(HashMap::new()));

/// Drop every memoised pixel digest at a frame boundary (§5 step 4).
pub fn invalidate_digest_cache() {
    if let Ok(mut guard) = DIGEST_MEMO.lock() {
        guard.clear();
    }
}

/// Compute or retrieve a content digest for an inline `RgbaImage`.
#[must_use]
pub fn image_content_digest(img: &image::RgbaImage) -> String {
    let ptr_key = (img.width(), img.height(), img.as_raw().as_ptr() as usize);
    if let Ok(guard) = DIGEST_MEMO.lock()
        && let Some(cached) = guard.get(&ptr_key)
    {
        return cached.clone();
    }
    let mut hasher = Sha256::new();
    Digest::update(&mut hasher, img.width().to_le_bytes());
    Digest::update(&mut hasher, img.height().to_le_bytes());
    Digest::update(&mut hasher, img.as_raw());
    let digest = hex::encode(&Digest::finalize(hasher)[..16]);
    if let Ok(mut guard) = DIGEST_MEMO.lock() {
        if guard.len() > 4096 {
            guard.clear();
        }
        guard.insert(ptr_key, digest.clone());
    }
    digest
}

/// Composite `layer.mask_texture_path` into alpha, then scale alpha by `layer.opacity`.
pub fn apply_mask_and_opacity(mut img: image::RgbaImage, layer: &SceneLayer) -> image::RgbaImage {
    if let Some(ref mask_path_str) = layer.mask_texture_path
        && !mask_path_str.is_empty()
    {
        let mask_path = Path::new(mask_path_str);
        if !mask_path.is_file() {
            tracing::warn!(
                mask_path = %mask_path.display(),
                layer_id = %layer.layer_id,
                "Mask texture missing; rendering without mask"
            );
        } else {
            match image::open(mask_path) {
                Ok(decoded) => {
                    let mask_gray =
                        if decoded.width() != img.width() || decoded.height() != img.height() {
                            image::imageops::resize(
                                &decoded.to_luma8(),
                                img.width(),
                                img.height(),
                                image::imageops::FilterType::Lanczos3,
                            )
                        } else {
                            decoded.to_luma8()
                        };
                    for (px, mask_px) in img.pixels_mut().zip(mask_gray.pixels()) {
                        px[3] = px[3].min(mask_px[0]);
                    }
                }
                Err(err) => {
                    tracing::warn!(
                        mask_path = %mask_path.display(),
                        layer_id = %layer.layer_id,
                        error = %err,
                        "Mask texture unreadable; rendering without mask"
                    );
                }
            }
        }
    }
    if layer.opacity < 1.0 {
        let clamped = layer.opacity.clamp(0.0, 1.0);
        for px in img.pixels_mut() {
            px[3] = ((f32::from(px[3]) * clamped).round()).clamp(0.0, 255.0) as u8;
        }
    }
    img
}

/// Resolve one layer into RGBA pixels with mask compositing and opacity.
///
/// # Errors
///
/// Returns `RendererError::Image` or `RendererError::Io` if reading `layer.texture_path` fails.
pub fn resolve_layer_pixels(layer: &SceneLayer) -> Result<image::RgbaImage, RendererError> {
    let base = if let Some(ref inline) = layer.image_data {
        Some(inline.clone())
    } else if !layer.texture_path.is_empty() {
        let tex_path = &layer.texture_path;
        let cached = PATH_PIXEL_CACHE
            .lock()
            .ok()
            .and_then(|mut cache| cache.get(tex_path));
        if let Some(hit) = cached {
            Some(hit)
        } else {
            let loaded = image::open(Path::new(tex_path))?.to_rgba8();
            if let Ok(mut cache) = PATH_PIXEL_CACHE.lock() {
                cache.insert(tex_path.clone(), loaded.clone());
            }
            Some(loaded)
        }
    } else {
        None
    };

    match base {
        Some(img) => Ok(apply_mask_and_opacity(img, layer)),
        None => Ok(blank_texture()),
    }
}

/// Build the canonical dedupe key for one layer's cached pixels.
#[must_use]
pub fn layer_cache_key(layer: &SceneLayer) -> Option<String> {
    let source = if let Some(ref inline) = layer.image_data {
        format!("sha:{}", image_content_digest(inline))
    } else if !layer.texture_path.is_empty() {
        format!("path:{}", layer.texture_path)
    } else {
        return None;
    };
    let mask = layer.mask_texture_path.as_deref().unwrap_or("-");
    Some(format!(
        "{}|{}|{:.4}|{}",
        layer.layer_id, source, layer.opacity, mask
    ))
}
