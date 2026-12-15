//! GPU/wgpu rasterizer pipeline built on `craft-gpu-wgpu`, `craft-gpu-null`,
//! `craft-gpu-device`, and `craft-gpu-providers`.
//!
//! Mirrors `modules/renderer/src/utility_gpu_rasterizer.py` (with WGSL shader
//! specs split into `utility_gpu_shaders.rs` per AES301). Imports `taxonomy_*`
//! only (AES201 #5).

use std::borrow::Cow;
use std::sync::{LazyLock, Mutex};

use craft_gpu::{GpuContext, WorkerKind};
use craft_gpu_null::NullContext;
use craft_gpu_wgpu::WgpuContext;
use psd_compositor::taxonomy_compositor_scene_vo::{SceneFrame, SceneLayer, SurfaceImageResolver};
use psd_compositor::taxonomy_compositor_warp_vo::{
    cached_perspective_coeffs, layer_bounding_box, layer_model_matrix, look_at, perspective,
    project_layer_corners,
};
use rayon::prelude::*;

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
    let effective_backend = match backend {
        RenderBackendKind::Gpu => {
            let ctx = WgpuContext::new(WorkerKind::Main);
            if ctx.has_device() && !ctx.is_device_lost() {
                let caps = GpuContext::caps(&ctx);
                *guard = EglPipelineState::initialized(
                    caps.backend_name,
                    caps.device_name,
                    (width, height),
                );
                RenderBackendKind::Gpu
            } else {
                let null_ctx = NullContext::new(WorkerKind::Main);
                let caps = GpuContext::caps(&null_ctx);
                *guard = EglPipelineState::initialized(
                    caps.backend_name,
                    caps.device_name,
                    (width, height),
                );
                RenderBackendKind::Cpu
            }
        }
        RenderBackendKind::Cpu => {
            let ctx = NullContext::new(WorkerKind::Main);
            let caps = GpuContext::caps(&ctx);
            *guard =
                EglPipelineState::initialized(caps.backend_name, caps.device_name, (width, height));
            RenderBackendKind::Cpu
        }
    };
    Ok(effective_backend)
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
    if out_w == 0 || out_h == 0 {
        return out;
    }
    let sw = src.width() as f32;
    let sh = src.height() as f32;
    let [a, b, c, d, e, f, g, h] = coeffs;
    let row_bytes = (out_w as usize) * 4;
    let dst_x0_f = dst_x0 as f32;
    let dst_y0_f = dst_y0 as f32;

    out.as_mut()
        .par_chunks_mut(row_bytes)
        .enumerate()
        .for_each(|(dy, out_row)| {
            let fy = (dy as f32) + dst_y0_f;
            for dx in 0..(out_w as usize) {
                let fx = (dx as f32) + dst_x0_f;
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
                    let off = dx * 4;
                    out_row[off..off + 4].copy_from_slice(&px.0);
                }
            }
        });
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

fn resolve_layer_image_with<'a>(
    layer: &'a SceneLayer,
    resolver: Option<&dyn SurfaceImageResolver>,
) -> Result<Cow<'a, image::RgbaImage>, RendererError> {
    if let Some(inline) = layer.pixels_ref()
        && layer.mask_texture_path.is_none()
        && (layer.opacity - 1.0).abs() <= 1e-6
    {
        return Ok(Cow::Borrowed(inline));
    }
    if let Some(res) = resolver {
        Ok(Cow::Owned(res.resolve_layer_image(layer)))
    } else {
        Ok(Cow::Owned(resolve_layer_pixels(layer)?))
    }
}

#[inline]
fn blend_normal_pixel(dst: &mut [u8], src: [u8; 4]) {
    let sa_u8 = src[3];
    if sa_u8 == 0 {
        return;
    }
    if sa_u8 == 255 {
        dst[..4].copy_from_slice(&src);
        return;
    }
    let sa = f32::from(sa_u8) / 255.0;
    let da = f32::from(dst[3]) / 255.0;
    let inv_sa = 1.0 - sa;
    let out_a = sa + da * inv_sa;
    if out_a <= 0.0 {
        dst[..4].copy_from_slice(&[0, 0, 0, 0]);
        return;
    }
    let inv_out_a = 1.0 / out_a;
    for c in 0..3 {
        let sc = f32::from(src[c]) / 255.0;
        let dc = f32::from(dst[c]) / 255.0;
        let out_c = (sc * sa + dc * da * inv_sa) * inv_out_a;
        dst[c] = (out_c * 255.0).round().clamp(0.0, 255.0) as u8;
    }
    dst[3] = (out_a * 255.0).round().clamp(0.0, 255.0) as u8;
}

/// Fast-path for 2D axis-aligned Normal-blended layers (no perspective/rotation).
/// Fuses sampling and alpha compositing in one parallel pass with zero temp buffer.
fn try_draw_axis_aligned_normal(
    canvas: &mut image::RgbaImage,
    pixels: &image::RgbaImage,
    dst_arr: [(f32, f32); 4],
) -> bool {
    let [(x0, y0), (x1, y1), (x2, y2), (x3, y3)] = dst_arr;
    if (x0 - x1).abs() > 1e-2
        || (x2 - x3).abs() > 1e-2
        || (y0 - y3).abs() > 1e-2
        || (y1 - y2).abs() > 1e-2
        || x2 <= x0
        || y1 <= y0
    {
        return false;
    }
    let out_w = canvas.width() as i32;
    let out_h = canvas.height() as i32;
    let dst_w_f = x2 - x0;
    let dst_h_f = y1 - y0;
    let sw = pixels.width() as f32;
    let sh = pixels.height() as f32;

    let cx0 = (x0.floor() as i32).max(0);
    let cy0 = (y0.floor() as i32).max(0);
    let cx1 = (x2.ceil() as i32).min(out_w);
    let cy1 = (y1.ceil() as i32).min(out_h);
    if cx1 <= cx0 || cy1 <= cy0 {
        return true;
    }

    let scale_x = sw / dst_w_f;
    let scale_y = sh / dst_h_f;
    let is_1to1 = (scale_x - 1.0).abs() < 1e-3
        && (scale_y - 1.0).abs() < 1e-3
        && (x0 - x0.round()).abs() < 1e-2
        && (y0 - y0.round()).abs() < 1e-2;
    let stride = (out_w as usize) * 4;
    let cx0_u = cx0 as usize;
    let cx1_u = cx1 as usize;
    let cy0_u = cy0 as usize;
    let cy1_u = cy1 as usize;

    if is_1to1 {
        let src_w = pixels.width() as i32;
        let src_h = pixels.height() as i32;
        let src_raw = pixels.as_raw();
        let ox = x0.round() as i32;
        let oy = y0.round() as i32;
        canvas.as_mut()[cy0_u * stride..cy1_u * stride]
            .par_chunks_mut(stride)
            .enumerate()
            .for_each(|(dy, dst_row)| {
                let sy = (cy0 + dy as i32) - oy;
                if sy < 0 || sy >= src_h {
                    return;
                }
                let src_row_off = (sy as usize) * (src_w as usize) * 4;
                for dx in cx0_u..cx1_u {
                    let sx = (dx as i32) - ox;
                    if sx < 0 || sx >= src_w {
                        continue;
                    }
                    let si = src_row_off + (sx as usize) * 4;
                    let di = dx * 4;
                    blend_normal_pixel(
                        &mut dst_row[di..di + 4],
                        [
                            src_raw[si],
                            src_raw[si + 1],
                            src_raw[si + 2],
                            src_raw[si + 3],
                        ],
                    );
                }
            });
        return true;
    }

    canvas.as_mut()[cy0_u * stride..cy1_u * stride]
        .par_chunks_mut(stride)
        .enumerate()
        .for_each(|(dy, dst_row)| {
            let fy = (cy0 + dy as i32) as f32;
            let sy = (fy - y0) * scale_y;
            if sy < -0.5 || sy > sh + 0.5 {
                return;
            }
            for dx in cx0_u..cx1_u {
                let fx = dx as f32;
                let sx = (fx - x0) * scale_x;
                if sx < -0.5 || sx > sw + 0.5 {
                    continue;
                }
                let px = bilinear_sample(pixels, sx, sy);
                if px[3] > 0 {
                    let di = dx * 4;
                    blend_normal_pixel(&mut dst_row[di..di + 4], px.0);
                }
            }
        });
    true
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
    if layer.blend_mode.eq_ignore_ascii_case("normal")
        && try_draw_axis_aligned_normal(canvas, pixels, dst_arr)
    {
        return;
    }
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
        .par_iter()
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
