//! Consolidated taxonomy value objects and pure matrix/pixel helpers for Render.
//!
//! Mirrors `modules/renderer/src/taxonomy_renderer_vo.py`.
//! Re-exports `InteractionSpriteVO` from `psd_compositor` per §5 step 4.

use std::num::NonZeroUsize;
use std::path::{Path, PathBuf};
use std::sync::{LazyLock, Mutex};

use lru::LruCache;
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

use psd_compositor::taxonomy_compositor_blend_vo::blend_nonnormal;
use psd_compositor::taxonomy_compositor_constant::TEXTURE_STORE_MAX_BYTES;
pub use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SurfaceImageResolver,
};
pub use psd_compositor::taxonomy_compositor_vo::InteractionSpriteVO;
pub use psd_compositor::taxonomy_compositor_warp_vo::Mat4;
use psd_compositor::taxonomy_compositor_warp_vo::{layer_model_matrix, look_at, perspective};
use psd_shared::taxonomy_common_vo::{BlendMode, FilePath};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PsdToMp4Config};

use crate::taxonomy_renderer_constant::{
    DEFAULT_PIXEL_FORMAT, FALLBACK_CRF, FALLBACK_PRESET, MOTION_BLUR_GAMMA,
    RENDER_TEXTURE_CACHE_LIMIT,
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
    /// Lazy frame stream to render (takes precedence over `frames` when set).
    pub frame_stream: Option<Box<dyn Iterator<Item = SceneFrame> + Send>>,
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
            frame_stream: None,
            total_frames: 0,
            fps: 30.0,
            output_path: None,
            config: None,
            progress_callback: None,
        }
    }
}

impl std::fmt::Debug for RendererRequestVO {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("RendererRequestVO")
            .field("operation", &self.operation)
            .field("frames_len", &self.frames.as_ref().map(Vec::len))
            .field("has_frame_stream", &self.frame_stream.is_some())
            .field("total_frames", &self.total_frames)
            .field("fps", &self.fps)
            .field("output_path", &self.output_path)
            .field("config", &self.config)
            .field(
                "progress_callback",
                &self.progress_callback.as_ref().map(|_| "<callback>"),
            )
            .finish()
    }
}

impl RendererRequestVO {
    /// Construct a `RenderVideo` request with `total_frames` inferred from `frames.len()`.
    #[must_use]
    pub fn render_video(frames: Vec<SceneFrame>, output_path: PathBuf) -> Self {
        let total_frames = frames.len();
        Self {
            operation: RendererOperationVO::RenderVideo,
            frames: Some(frames),
            total_frames,
            output_path: Some(output_path),
            ..Self::default()
        }
    }

    /// Construct a `Cancel` request.
    #[must_use]
    pub fn cancel() -> Self {
        Self {
            operation: RendererOperationVO::Cancel,
            ..Self::default()
        }
    }

    /// Construct a `GetActive` request.
    #[must_use]
    pub fn get_active() -> Self {
        Self {
            operation: RendererOperationVO::GetActive,
            ..Self::default()
        }
    }

    /// Construct a `SetProgressCallback` request.
    #[must_use]
    pub fn set_progress_callback(progress_callback: RendererProgressCallback) -> Self {
        Self {
            operation: RendererOperationVO::SetProgressCallback,
            progress_callback: Some(progress_callback),
            ..Self::default()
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

impl std::fmt::Debug for RecordingParams {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("RecordingParams")
            .field("output_path", &self.output_path)
            .field("size", &self.size)
            .field("fps", &self.fps)
            .field("codec", &self.codec)
            .field("crf", &self.crf)
            .field("preset", &self.preset)
            .field(
                "progress_callback",
                &self.progress_callback.as_ref().map(|_| "<callback>"),
            )
            .field("target_frames", &self.target_frames)
            .field("aspect_ratio", &self.aspect_ratio)
            .field("config", &self.config)
            .field("png_sequence", &self.png_sequence)
            .finish()
    }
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

struct CachedImageEntry {
    image: image::RgbaImage,
    bytes: usize,
}

/// Byte-bounded LRU cache for decoded `RgbaImage` surfaces.
pub struct ByteBoundedImageCache {
    entries: LruCache<String, CachedImageEntry>,
    total_bytes: usize,
    max_entries: usize,
}

impl ByteBoundedImageCache {
    /// Construct a cache bounded by `max_entries` and `TEXTURE_STORE_MAX_BYTES`.
    #[must_use]
    pub fn new(max_entries: usize) -> Self {
        let clamped = max_entries.max(1);
        let cap = NonZeroUsize::new(clamped).unwrap_or(NonZeroUsize::MIN);
        Self {
            entries: LruCache::new(cap),
            total_bytes: 0,
            max_entries: clamped,
        }
    }

    /// Retrieve a cloned image if present, promoting it as most-recently-used.
    pub fn get(&mut self, key: &str) -> Option<image::RgbaImage> {
        self.entries.get(key).map(|entry| entry.image.clone())
    }

    /// Return whether `key` is currently present in the cache without altering LRU order.
    #[must_use]
    pub fn contains(&self, key: &str) -> bool {
        self.entries.contains(key)
    }

    /// Insert or update an image entry, evicting LRU entries to satisfy byte and count caps.
    pub fn put(&mut self, key: String, image: image::RgbaImage) {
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
        while self.entries.len() >= self.max_entries {
            if let Some((_, evicted)) = self.entries.pop_lru() {
                self.total_bytes = self.total_bytes.saturating_sub(evicted.bytes);
            } else {
                break;
            }
        }
        self.total_bytes = self.total_bytes.saturating_add(bytes);
        self.entries.put(key, CachedImageEntry { image, bytes });
    }

    /// Drop all cached entries and reset byte accounting.
    pub fn clear(&mut self) {
        self.entries.clear();
        self.total_bytes = 0;
    }

    /// Current cached entry count.
    #[must_use]
    pub fn len(&self) -> usize {
        self.entries.len()
    }

    /// Whether the cache is empty.
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.entries.is_empty()
    }

    /// Current total cached pixel bytes.
    #[must_use]
    pub const fn total_bytes(&self) -> usize {
        self.total_bytes
    }
}

static PATH_PIXEL_CACHE: LazyLock<Mutex<ByteBoundedImageCache>> =
    LazyLock::new(|| Mutex::new(ByteBoundedImageCache::new(RENDER_TEXTURE_CACHE_LIMIT)));

/// Frame-boundary digest invalidation hook (`ISurfaceDigestProtocol`, §5 step 4).
///
/// Digests are computed directly from immutable image contents without pointer-address
/// memoization, so this hook is a deliberate no-op.
pub fn invalidate_digest_cache() {}

/// Compute a SHA-256 content digest prefix for an inline `RgbaImage`.
#[must_use]
pub fn image_content_digest(img: &image::RgbaImage) -> String {
    let mut hasher = Sha256::new();
    Digest::update(&mut hasher, img.width().to_le_bytes());
    Digest::update(&mut hasher, img.height().to_le_bytes());
    Digest::update(&mut hasher, img.as_raw());
    hex::encode(&Digest::finalize(hasher)[..16])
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
    let base = if let Some(inline) = layer.pixels_ref() {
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
                cache.put(tex_path.clone(), loaded.clone());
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
    let source = if let Some(ref shared) = layer.shared_image_data {
        format!("arc:{:p}", std::sync::Arc::as_ptr(shared))
    } else if let Some(ref inline) = layer.image_data {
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

/// Interpolate the `projection * view` matrix between two frames at `progress`.
#[must_use]
pub fn lerp_view_projection(start: &SceneFrame, end: &SceneFrame, progress: f32) -> Mat4 {
    let t = progress.clamp(0.0, 1.0);
    let start_size = (start.output_size.0 as usize, start.output_size.1 as usize);
    let end_size = (end.output_size.0 as usize, end.output_size.1 as usize);
    let start_pv = mat4_mul(
        &perspective(&start.camera, start_size),
        &look_at(&start.camera),
    );
    let end_pv = mat4_mul(&perspective(&end.camera, end_size), &look_at(&end.camera));
    lerp_model_matrix_mat4(&start_pv, &end_pv, t)
}

/// Interpolate a layer's model matrix between `start_layer` and `end_layer` at `progress`.
#[must_use]
pub fn lerp_layer_matrix(
    start_layer: &SceneLayer,
    end_layer: &SceneLayer,
    width_px: u32,
    height_px: u32,
    progress: f32,
) -> Mat4 {
    let t = progress.clamp(0.0, 1.0);
    let a = layer_model_matrix(start_layer, width_px as f32, height_px as f32);
    let b = layer_model_matrix(end_layer, width_px as f32, height_px as f32);
    lerp_model_matrix_mat4(&a, &b, t)
}

/// Parse a Photoshop blend-mode key string into a `BlendMode` (defaults to `Normal`).
#[must_use]
pub fn parse_blend_mode(key: &str) -> BlendMode {
    match key.trim().to_ascii_lowercase().as_str() {
        "multiply" => BlendMode::Multiply,
        "screen" => BlendMode::Screen,
        "overlay" => BlendMode::Overlay,
        "darken" => BlendMode::Darken,
        "lighten" => BlendMode::Lighten,
        "color_dodge" | "color dodge" => BlendMode::ColorDodge,
        "color_burn" | "color burn" => BlendMode::ColorBurn,
        "hard_light" | "hard light" => BlendMode::HardLight,
        "soft_light" | "soft light" => BlendMode::SoftLight,
        "difference" => BlendMode::Difference,
        "exclusion" => BlendMode::Exclusion,
        "hue" => BlendMode::Hue,
        "saturation" => BlendMode::Saturation,
        "color" => BlendMode::Color,
        "luminosity" => BlendMode::Luminosity,
        _ => BlendMode::Normal,
    }
}

/// Composite a pre-warped `RgbaImage` layer onto `canvas` using `mode_key`.
pub fn composite_layer_rgba(
    canvas: &mut image::RgbaImage,
    warped: &image::RgbaImage,
    mode_key: &str,
) {
    composite_layer_rgba_region(canvas, warped, mode_key, 0, 0);
}

/// Composite `warped` onto `canvas` at `(ox, oy)` using `mode_key`.
///
/// Equivalent to `composite_layer_rgba` on a full-canvas `warped`, but touches
/// only the region covered by `warped`, so per-layer cost scales with the
/// layer's bounding box rather than the whole canvas.
pub fn composite_layer_rgba_region(
    canvas: &mut image::RgbaImage,
    warped: &image::RgbaImage,
    mode_key: &str,
    ox: u32,
    oy: u32,
) {
    let mode = parse_blend_mode(mode_key);
    let width = warped.width().min(canvas.width().saturating_sub(ox));
    let height = warped.height().min(canvas.height().saturating_sub(oy));
    if width == 0 || height == 0 {
        return;
    }
    if mode == BlendMode::Normal {
        use rayon::prelude::*;
        let cw = canvas.width() as usize;
        let ww = warped.width() as usize;
        let ox_u = ox as usize;
        let oy_u = oy as usize;
        let row_w = width as usize;
        let row_h = height as usize;
        let warped_raw = warped.as_raw();
        let canvas_raw = canvas.as_mut();
        let stride = cw * 4;
        canvas_raw[oy_u * stride..(oy_u + row_h) * stride]
            .par_chunks_mut(stride)
            .enumerate()
            .for_each(|(y, dst_row)| {
                let src_row_start = y * ww * 4;
                for x in 0..row_w {
                    let si = src_row_start + x * 4;
                    let sa_u8 = warped_raw[si + 3];
                    if sa_u8 == 0 {
                        continue;
                    }
                    let di = (ox_u + x) * 4;
                    if sa_u8 == 255 {
                        dst_row[di..di + 4].copy_from_slice(&warped_raw[si..si + 4]);
                        continue;
                    }
                    let sa = f32::from(sa_u8) / 255.0;
                    let da = f32::from(dst_row[di + 3]) / 255.0;
                    let inv_sa = 1.0 - sa;
                    let out_a = sa + da * inv_sa;
                    if out_a <= 0.0 {
                        dst_row[di..di + 4].copy_from_slice(&[0, 0, 0, 0]);
                        continue;
                    }
                    let inv_out_a = 1.0 / out_a;
                    for c in 0..3 {
                        let sc = f32::from(warped_raw[si + c]) / 255.0;
                        let dc = f32::from(dst_row[di + c]) / 255.0;
                        let out_c = (sc * sa + dc * da * inv_sa) * inv_out_a;
                        dst_row[di + c] = (out_c * 255.0).round().clamp(0.0, 255.0) as u8;
                    }
                    dst_row[di + 3] = (out_a * 255.0).round().clamp(0.0, 255.0) as u8;
                }
            });
        return;
    }

    // Non-normal blend: crop the covered subregion of the warp, blend only
    // that region, and write it back. Pixels under zero-alpha sources are the
    // identity in the W3C model, so blending only the covered region matches
    // blending a full-canvas aligned image.
    let mut base_region = image::RgbaImage::new(width, height);
    let mut warp_region = image::RgbaImage::new(width, height);
    for y in 0..height {
        for x in 0..width {
            base_region.put_pixel(x, y, *canvas.get_pixel(x + ox, y + oy));
            warp_region.put_pixel(x, y, *warped.get_pixel(x, y));
        }
    }
    if let Ok(blended) = blend_nonnormal(&base_region, &warp_region, mode_key) {
        for y in 0..height {
            for x in 0..width {
                canvas.put_pixel(x + ox, y + oy, *blended.get_pixel(x, y));
            }
        }
    }
}

/// Accumulate RGBA8 shutter samples in linear light (`gamma = 2.2`) and resolve to sRGB uint8.
///
/// # Errors
///
/// Returns `RendererError::Rasterization` when sample/weight counts or byte lengths mismatch.
pub fn accumulate_rgba_linear_light(
    samples: &[&[u8]],
    weights: &[f32],
    width: usize,
    height: usize,
) -> Result<Vec<u8>, RendererError> {
    if samples.is_empty() || samples.len() != weights.len() {
        return Err(RendererError::Rasterization(
            "motion blur requires matching non-empty samples and weights".to_owned(),
        ));
    }
    let expected = width.saturating_mul(height).saturating_mul(4);
    if samples.iter().any(|s| s.len() != expected) {
        return Err(RendererError::Rasterization(format!(
            "motion-blur sample must contain {expected} RGBA bytes"
        )));
    }
    let total_weight: f32 = weights.iter().copied().sum();
    if total_weight <= 0.0 || !total_weight.is_finite() {
        return Err(RendererError::Rasterization(
            "motion-blur weights must have a positive finite sum".to_owned(),
        ));
    }
    if samples.len() == 1 {
        return Ok(samples[0].to_vec());
    }

    let mut lut = [0.0f32; 256];
    for (i, slot) in lut.iter_mut().enumerate() {
        *slot = (i as f32 / 255.0).powf(MOTION_BLUR_GAMMA);
    }

    use rayon::prelude::*;
    let norm_weights: Vec<f32> = weights.iter().map(|w| w / total_weight).collect();
    let inv_gamma = 1.0 / MOTION_BLUR_GAMMA;
    let mut output = vec![0u8; expected];
    let row_bytes = width * 4;

    if row_bytes > 0 {
        output
            .par_chunks_mut(row_bytes)
            .enumerate()
            .for_each(|(y, out_row)| {
                let row_offset = y * row_bytes;
                for x in 0..width {
                    let px_off = x * 4;
                    let base = row_offset + px_off;
                    let mut r_lin = 0.0f32;
                    let mut g_lin = 0.0f32;
                    let mut b_lin = 0.0f32;
                    let mut a_acc = 0.0f32;
                    for (sample, &w) in samples.iter().zip(&norm_weights) {
                        r_lin += lut[usize::from(sample[base])] * w;
                        g_lin += lut[usize::from(sample[base + 1])] * w;
                        b_lin += lut[usize::from(sample[base + 2])] * w;
                        a_acc += f32::from(sample[base + 3]) * w;
                    }
                    out_row[px_off] = (r_lin.max(0.0).powf(inv_gamma) * 255.0)
                        .round()
                        .clamp(0.0, 255.0) as u8;
                    out_row[px_off + 1] = (g_lin.max(0.0).powf(inv_gamma) * 255.0)
                        .round()
                        .clamp(0.0, 255.0) as u8;
                    out_row[px_off + 2] = (b_lin.max(0.0).powf(inv_gamma) * 255.0)
                        .round()
                        .clamp(0.0, 255.0) as u8;
                    out_row[px_off + 3] = a_acc.round().clamp(0.0, 255.0) as u8;
                }
            });
    }

    Ok(output)
}
