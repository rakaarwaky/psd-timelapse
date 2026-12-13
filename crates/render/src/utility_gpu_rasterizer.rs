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
    cached_perspective_coeffs, layer_bounding_box, project_layer_corners,
};

use crate::taxonomy_renderer_blend_vo::composite_layer_rgba;
use crate::taxonomy_renderer_egl_vo::EglPipelineState;
use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_fbo_accum_vo::accumulate_rgba_linear_light;
use crate::taxonomy_renderer_gpu_interp_vo::{lerp_layer_matrix, lerp_view_projection};
use crate::taxonomy_renderer_vo::{
    Mat4, RenderBackendKind, layer_model_matrix_mat4, look_at_mat4, mat4_mul, perspective_mat4,
    resolve_layer_pixels,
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
    let _providers_count = craft_gpu_providers::register_all().len();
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

fn warp_rgba_perspective(
    src: &image::RgbaImage,
    coeffs: [f32; 8],
    out_w: u32,
    out_h: u32,
    bbox: (i32, i32, i32, i32),
) -> image::RgbaImage {
    let mut out = image::RgbaImage::new(out_w, out_h);
    let (min_x, min_y, max_x, max_y) = bbox;
    let x0 = min_x.max(0) as u32;
    let y0 = min_y.max(0) as u32;
    let x1 = (max_x + 1).min(out_w as i32).max(0) as u32;
    let y1 = (max_y + 1).min(out_h as i32).max(0) as u32;
    let sw = src.width() as f32;
    let sh = src.height() as f32;
    let [a, b, c, d, e, f, g, h] = coeffs;

    for dy in y0..y1 {
        let fy = dy as f32 + 0.5;
        for dx in x0..x1 {
            let fx = dx as f32 + 0.5;
            let denom = g * fx + h * fy + 1.0;
            if denom.abs() <= 1e-8 {
                continue;
            }
            let sx = (a * fx + b * fy + c) / denom;
            let sy = (d * fx + e * fy + f) / denom;
            if sx < 0.0 || sx >= sw || sy < 0.0 || sy >= sh {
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
    let p00 = img.get_pixel(x0, y0);
    let p10 = img.get_pixel(x1, y0);
    let p01 = img.get_pixel(x0, y1);
    let p11 = img.get_pixel(x1, y1);
    let mut rgba = [0u8; 4];
    for c in 0..4 {
        let top = f32::from(p00[c]) * (1.0 - fx) + f32::from(p10[c]) * fx;
        let bot = f32::from(p01[c]) * (1.0 - fx) + f32::from(p11[c]) * fx;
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
    let src_corners = [(0.0, sh), (sw, sh), (sw, 0.0), (0.0, 0.0)];
    let Some(coeffs) = cached_perspective_coeffs(src_corners, dst_arr) else {
        return;
    };
    let bx = bbox.x.floor() as i32;
    let by = bbox.y.floor() as i32;
    let bw = bbox.width.ceil() as i32;
    let bh = bbox.height.ceil() as i32;
    let warped = warp_rgba_perspective(
        pixels,
        coeffs,
        canvas.width(),
        canvas.height(),
        (bx, by, bx + bw, by + bh),
    );
    composite_layer_rgba(canvas, &warped, &layer.blend_mode);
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
    let view = look_at_mat4(&scene_frame.camera);
    let proj = perspective_mat4(&scene_frame.camera, (out_w as usize, out_h as usize));
    let pv = mat4_mul(&proj, &view);

    for layer in &scene_frame.layers {
        if !layer.visible || layer.opacity <= 0.0 {
            continue;
        }
        let pixels = resolve_layer_image_with(layer, resolver)?;
        if pixels.width() <= 1 && pixels.height() <= 1 && pixels.get_pixel(0, 0)[3] == 0 {
            continue;
        }
        let model = layer_model_matrix_mat4(layer, pixels.width(), pixels.height());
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
        if pixels.width() <= 1 && pixels.height() <= 1 && pixels.get_pixel(0, 0)[3] == 0 {
            continue;
        }
        let start_layer = start_frame
            .layers
            .iter()
            .find(|l| l.layer_id == end_layer.layer_id);
        let model = match start_layer {
            Some(sl) => lerp_layer_matrix(sl, end_layer, pixels.width(), pixels.height(), progress),
            None => layer_model_matrix_mat4(end_layer, pixels.width(), pixels.height()),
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
