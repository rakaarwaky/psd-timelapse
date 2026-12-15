//! GPU/wgpu rasterizer pipeline built on `craft-gpu-wgpu`, `craft-gpu-null`,
//! `craft-gpu-device`, and `craft-gpu-providers`.
//!
//! Mirrors `modules/renderer/src/utility_gpu_rasterizer.py` (with WGSL shader
//! specs split into `utility_gpu_shaders.rs` per AES301). Imports `taxonomy_*`
//! only (AES201 #5).

use std::sync::{LazyLock, Mutex};

use craft_gpu::{GpuContext, WorkerKind};
use craft_gpu_null::NullContext;
use craft_gpu_wgpu::WgpuContext;
use psd_compositor::taxonomy_compositor_scene_vo::{SceneFrame, SceneLayer, SurfaceImageResolver};
use psd_compositor::taxonomy_compositor_warp_vo::{
    cached_perspective_coeffs, layer_bounding_box, layer_model_matrix, look_at, perspective,
    project_layer_corners,
};

use crate::taxonomy_renderer_egl_vo::EglPipelineState;
use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_vo::{
    Mat4, RenderBackendKind, accumulate_rgba_linear_light, composite_layer_rgba_region, lerp_layer_matrix,
    lerp_view_projection, mat4_mul, resolve_layer_pixels,
};

static GPU_PIPELINE_STATE: LazyLock<Mutex<EglPipelineState>> =
    LazyLock::new(|| Mutex::new(EglPipelineState::default()));

/// Probe whether a hardware/wgpu adapter is available in this environment.
#[must_use]
pub fn probe_gpu_backend() -> RenderBackendKind {
    if std::env::var("PSD_RASTER_BACKEND")
        .map(|v| v.trim().eq_ignore_ascii_case("cpu"))
        .unwrap_or(false)
    {
        return RenderBackendKind::Cpu;
    }
    let caps = craft_gpu_wgpu::probe_caps();
    let name = caps.device_name.to_ascii_lowercase();
    if name.contains("no-adapter") || name.contains("probe-not-run") || name.is_empty() {
        RenderBackendKind::Cpu
    } else {
        RenderBackendKind::Gpu
    }
}

/// Initialize the GPU (or `craft-gpu-null` headless) pipeline for `(width, height)`.
///
/// # Errors
///
/// Returns `RendererError::GpuInitialization` if dimensions are zero or the lock is poisoned.
pub fn init_gpu_pipeline(width: usize, height: usize) -> Result<RenderBackendKind, RendererError> {
    if width == 0 || height == 0 {
        return Err(RendererError::GpuInitialization(
            "GPU pipeline dimensions must be positive".to_owned(),
        ));
    }
    let mut guard = GPU_PIPELINE_STATE
        .lock()
        .map_err(|_| RendererError::GpuInitialization("GPU pipeline lock poisoned".to_owned()))?;

    let backend = probe_gpu_backend();
    let _ = craft_gpu_providers::register_all();
    match backend {
        RenderBackendKind::Gpu => {
            let ctx = WgpuContext::new(WorkerKind::Main);
            let caps = GpuContext::caps(&ctx);
            *guard =
                EglPipelineState::initialized(caps.backend_name, caps.device_name, (width, height));
        }
        RenderBackendKind::Cpu => {
            let ctx = NullContext::new(WorkerKind::Main);
            let caps = GpuContext::caps(&ctx);
            *guard =
                EglPipelineState::initialized(caps.backend_name, caps.device_name, (width, height));
        }
    }
    Ok(backend)
}

/// Return a snapshot of the current pipeline state and registered provider count.
#[must_use]
pub fn gpu_pipeline_snapshot() -> (EglPipelineState, usize) {
    let providers = craft_gpu_providers::register_all().len();
    match GPU_PIPELINE_STATE.lock() {
        Ok(guard) => (guard.clone(), providers),
        Err(_) => (EglPipelineState::default(), providers),
    }
}

/// Release the active GPU/null pipeline resources.
pub fn release_gpu_pipeline() {
    if let Ok(mut guard) = GPU_PIPELINE_STATE.lock() {
        guard.reset();
    }
}

/// Warp `src` with perspective coefficients sampled at canvas-absolute
/// coordinates, emitting only the `bw x bh` region whose top-left sits at
/// `(dst_x0, dst_y0)` in canvas space. Sampling `fy = dy + dst_y0` keeps the
/// output bytes identical to a full-canvas warp cropped to that region.
fn warp_rgba_perspective_region(
    src: &image::RgbaImage,
    coeffs: [f32; 8],
    out_w: u32,
    out_h: u32,
    dst_x0: i32,
    dst_y0: i32,
) -> image::RgbaImage {
    let mut out = image::RgbaImage::new(out_w, out_h);
    let sw = src.width() as f32;
    let sh = src.height() as f32;
    let [a, b, c, d, e, f, g, h] = coeffs;

    for dy in 0..out_h {
        let fy = (dy as f32) + dst_y0 as f32;
        for dx in 0..out_w {
            let fx = (dx as f32) + dst_x0 as f32;
            let denom = g * fx + h * fy + 1.0;
            if denom.abs() <= 1e-8 {
                continue;
            }
            let sx = (a * fx + b * fy + c) / denom;
            let sy = (d * fx + e * fy + f) / denom;
            if sx < -0.5 || sx > sw + 0.5 || sy < -0.5 || sy > sh + 0.5 {
                continue;
            }
            let px = bilinear_sample(src, sx, sy);
            if px[3] > 0 {
                out.put_pixel(dx, dy, px);
            }
        }
    }
    out
}

fn bilinear_sample(img: &image::RgbaImage, x: f32, y: f32) -> image::Rgba<u8> {
    let max_x = img.width().saturating_sub(1);
    let max_y = img.height().saturating_sub(1);
    let x0 = (x.floor().max(0.0) as u32).min(max_x);
    let y0 = (y.floor().max(0.0) as u32).min(max_y);
    let x1 = (x0 + 1).min(max_x);
    let y1 = (y0 + 1).min(max_y);
    let fx = x - x0 as f32;
    let fy = y - y0 as f32;
    let raw = img.as_raw();
    let w = img.width() as usize;
    let i00 = ((y0 as usize) * w + (x0 as usize)) * 4;
    let i10 = ((y0 as usize) * w + (x1 as usize)) * 4;
    let i01 = ((y1 as usize) * w + (x0 as usize)) * 4;
    let i11 = ((y1 as usize) * w + (x1 as usize)) * 4;
    let mut rgba = [0u8; 4];
    for c in 0..4 {
        let p00 = f32::from(raw[i00 + c]);
        let p10 = f32::from(raw[i10 + c]);
        let p01 = f32::from(raw[i01 + c]);
        let p11 = f32::from(raw[i11 + c]);
        let top = p00 * (1.0 - fx) + p10 * fx;
        let bot = p01 * (1.0 - fx) + p11 * fx;
        rgba[c] = (top * (1.0 - fy) + bot * fy).round().clamp(0.0, 255.0) as u8;
    }
    image::Rgba(rgba)
}

fn resolve_layer_image_with(
    layer: &SceneLayer,
    resolver: Option<&dyn SurfaceImageResolver>,
) -> Result<image::RgbaImage, RendererError> {
    if let Some(res) = resolver {
        Ok(res.resolve_layer_image(layer))
    } else {
        resolve_layer_pixels(layer)
    }
}

fn draw_layer_onto_canvas(
    canvas: &mut image::RgbaImage,
    layer: &SceneLayer,
    pixels: &image::RgbaImage,
    mvp: &Mat4,
) {
    let out_w = canvas.width() as usize;
    let out_h = canvas.height() as usize;
    let (dst_corners, maybe_bbox) = project_layer_corners(mvp, out_w, out_h);
    let Some(bbox) = maybe_bbox.or_else(|| layer_bounding_box(&dst_corners, out_w, out_h)) else {
        return;
    };
    if dst_corners.len() < 4 {
        return;
    }
    let dst_arr = [
        dst_corners[0],
        dst_corners[1],
        dst_corners[2],
        dst_corners[3],
    ];
    let sw = pixels.width() as f32;
    let sh = pixels.height() as f32;
    let src_corners = [(0.0, 0.0), (0.0, sh), (sw, sh), (sw, 0.0)];
    let Some(coeffs) = cached_perspective_coeffs(src_corners, dst_arr) else {
        return;
    };
    let bx = bbox.x.floor() as i32;
    let by = bbox.y.floor() as i32;
    let bw = bbox.width.ceil() as i32;
    let bh = bbox.height.ceil() as i32;
    let warped = warp_rgba_perspective_region(
        pixels,
        coeffs,
        bw as u32,
        bh as u32,
        bx,
        by,
    );
    composite_layer_rgba_region(canvas, &warped, &layer.blend_mode, bx as u32, by as u32);
}

/// Render a single `SceneFrame` through the GPU/null pipeline.
///
/// # Errors
///
/// Returns `RendererError::Rasterization` on invalid dimensions or pixel decode failure.
pub fn render_frame_gpu(
    scene_frame: &SceneFrame,
    resolver: Option<&dyn SurfaceImageResolver>,
) -> Result<image::RgbaImage, RendererError> {
    let (out_w, out_h) = scene_frame.output_size;
    if out_w == 0 || out_h == 0 {
        return Err(RendererError::Rasterization(
            "SceneFrame output_size must be positive".to_owned(),
        ));
    }
    let mut canvas = image::RgbaImage::new(out_w, out_h);
    let view = look_at(&scene_frame.camera);
    let proj = perspective(&scene_frame.camera, (out_w as usize, out_h as usize));
    let pv = mat4_mul(&proj, &view);

    for layer in &scene_frame.layers {
        if !layer.visible || layer.opacity <= 0.0 {
            continue;
        }
        let pixels = resolve_layer_image_with(layer, resolver)?;
        if is_blank_or_empty(&pixels) {
            continue;
        }
        let model = layer_model_matrix(layer, pixels.width() as f32, pixels.height() as f32);
        let mvp = mat4_mul(&pv, &model);
        draw_layer_onto_canvas(&mut canvas, layer, &pixels, &mvp);
    }

    Ok(canvas)
}

/// Render a batch of `SceneFrame`s sequentially.
///
/// # Errors
///
/// Returns `RendererError` if any frame fails to rasterize.
pub fn render_batch_gpu(
    scene_frames: &[SceneFrame],
    resolver: Option<&dyn SurfaceImageResolver>,
) -> Result<Vec<image::RgbaImage>, RendererError> {
    scene_frames
        .iter()
        .map(|sf| render_frame_gpu(sf, resolver))
        .collect()
}

/// Render one interpolated shutter sub-sample between `start_frame` and `end_frame`.
///
/// # Errors
///
/// Returns `RendererError` on invalid dimensions or pixel decode failure.
pub fn render_interp_gpu(
    start_frame: &SceneFrame,
    end_frame: &SceneFrame,
    progress: f32,
    resolver: Option<&dyn SurfaceImageResolver>,
) -> Result<image::RgbaImage, RendererError> {
    let (out_w, out_h) = end_frame.output_size;
    if out_w == 0 || out_h == 0 {
        return Err(RendererError::Rasterization(
            "SceneFrame output_size must be positive".to_owned(),
        ));
    }
    let mut canvas = image::RgbaImage::new(out_w, out_h);
    let pv = lerp_view_projection(start_frame, end_frame, progress);

    for end_layer in &end_frame.layers {
        if !end_layer.visible || end_layer.opacity <= 0.0 {
            continue;
        }
        let pixels = resolve_layer_image_with(end_layer, resolver)?;
        if is_blank_or_empty(&pixels) {
            continue;
        }
        let start_layer = start_frame
            .layers
            .iter()
            .find(|l| l.layer_id == end_layer.layer_id);
        let model = match start_layer {
            Some(sl) => lerp_layer_matrix(sl, end_layer, pixels.width(), pixels.height(), progress),
            None => layer_model_matrix(end_layer, pixels.width() as f32, pixels.height() as f32),
        };
        let mvp = mat4_mul(&pv, &model);
        draw_layer_onto_canvas(&mut canvas, end_layer, &pixels, &mvp);
    }
    Ok(canvas)
}

/// Render a shutter group and accumulate in linear light.
///
/// # Errors
///
/// Returns `RendererError` when `scene_frames` is empty or rasterization/accumulation fails.
pub fn render_batch_accumulated_gpu(
    scene_frames: &[SceneFrame],
    weights: &[f32],
    resolver: Option<&dyn SurfaceImageResolver>,
) -> Result<image::RgbaImage, RendererError> {
    let first = scene_frames.first().ok_or_else(|| {
        RendererError::Rasterization("render_batch_accumulated requires at least one frame".into())
    })?;
    let (width, height) = first.output_size;
    let rendered = render_batch_gpu(scene_frames, resolver)?;
    let slices: Vec<&[u8]> = rendered.iter().map(|img| img.as_raw().as_slice()).collect();
    let accumulated =
        accumulate_rgba_linear_light(&slices, weights, width as usize, height as usize)?;
    image::RgbaImage::from_raw(width, height, accumulated).ok_or_else(|| {
        RendererError::Rasterization("Accumulated buffer dimensions mismatch".to_owned())
    })
}

fn is_blank_or_empty(pixels: &image::RgbaImage) -> bool {
    pixels.width() == 0
        || pixels.height() == 0
        || (pixels.width() == 1 && pixels.height() == 1 && pixels.get_pixel(0, 0)[3] == 0)
}
