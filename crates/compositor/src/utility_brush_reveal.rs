//! Stateless pixel masking and brush reveal utility functions.
//!
//! Mirrors `modules/compositor/src/utility_brush_reveal.py`. Utility files
//! import taxonomy (+ shared/scripting taxonomy) only (AES201 scope #5); the
//! silhouette cache is caller-owned (a utility holds no state across calls).

use image::RgbaImage;
use psd_shared::taxonomy_common_vo::as_float;
use serde_json::Value;

use crate::taxonomy_compositor_cache_vo::{
    SilhouetteAlphaCache, select_keyframe_at_frame, validate_visible_range,
};
use crate::taxonomy_compositor_constant::{
    REVEAL_AXIS_X, REVEAL_AXIS_Y, SILHOUETTE_CACHE_LIMIT, SILHOUETTE_CACHE_MAX_BYTES,
};
use crate::taxonomy_compositor_vo::{RootLayerRecord, SilhouetteLayerRef};

/// Return the active brush pressure/progress at a frame.
#[must_use]
pub fn manifest_brush_progress(animator_layer: &Value, frame_index: usize) -> f32 {
    let raw_keyframes = animator_layer.get("brush_keyframes");
    let Some(keyframes) = raw_keyframes.and_then(Value::as_array) else {
        return 1.0;
    };
    if keyframes.is_empty() {
        return 1.0;
    }
    let selected = select_keyframe_at_frame(keyframes, frame_index);
    let Some(selected) = selected else {
        return 0.0;
    };
    let raw = selected
        .get("pressure")
        .or_else(|| selected.get("progress"));
    as_float(raw, 0.0).clamp(0.0, 1.0)
}

/// Return post-reveal silhouette clip progress for a manifest layer.
#[must_use]
pub fn manifest_clip_progress(manifest_layer: &Value, frame_index: usize, fps: f32) -> f32 {
    let visible_range = manifest_layer
        .get("visible_range")
        .cloned()
        .unwrap_or(serde_json::json!([0, 0]));
    let Some((start_frame, end_frame)) = validate_visible_range(&visible_range) else {
        return 1.0;
    };
    let clip_duration = as_float(manifest_layer.get("clip_duration"), 0.0);
    if clip_duration <= 0.0 {
        return 1.0;
    }
    let clip_frames = (clip_duration * fps).round() as usize;
    let reveal_end_frame = end_frame.saturating_sub(clip_frames);
    if frame_index < start_frame.max(reveal_end_frame) {
        return 0.0;
    }
    if frame_index >= end_frame {
        return 1.0;
    }
    (frame_index - reveal_end_frame) as f32 / (clip_frames.max(1)) as f32
}

fn reveal_axis(direction: &str) -> &'static str {
    if direction == "top" || direction == "bottom" {
        REVEAL_AXIS_Y
    } else {
        REVEAL_AXIS_X
    }
}

fn axis_spans(width: u32, height: u32, axis: &str) -> (u32, u32) {
    if axis == REVEAL_AXIS_Y {
        (height, width)
    } else {
        (width, height)
    }
}

/// Apply a directional soft-edged reveal alpha mask to a layer image.
#[must_use]
pub fn apply_brush_reveal(
    image: &RgbaImage,
    progress: f32,
    source_direction: &str,
    edge_radius_px: f32,
    brush_size: Option<f32>,
) -> RgbaImage {
    if progress <= 0.0 {
        return RgbaImage::new(image.width(), image.height());
    }
    let (width, height) = (image.width(), image.height());
    let axis = reveal_axis(source_direction);
    let forward = source_direction == "top" || source_direction == "left";
    let radius = brush_size.unwrap_or(edge_radius_px).max(1.0) as u32;

    let clamped = progress.clamp(0.0, 1.0);
    let (span, _cross) = axis_spans(width, height, axis);
    let frontier = (span as f32 * clamped) as u32;

    let mut out = image.clone();
    for y in 0..height {
        for x in 0..width {
            let reveal_alpha = if axis == REVEAL_AXIS_Y {
                reveal_value_along(y, span, frontier, forward, radius)
            } else {
                reveal_value_along(x, span, frontier, forward, radius)
            };
            let current = image.get_pixel(x, y);
            let combined = (current[3] as f32 * f32::from(reveal_alpha) / 255.0) as u8;
            out.put_pixel(
                x,
                y,
                image::Rgba([current[0], current[1], current[2], combined]),
            );
        }
    }
    out
}

fn reveal_value_along(coordinate: u32, span: u32, frontier: u32, forward: bool, radius: u32) -> u8 {
    if frontier >= span {
        return 255;
    }
    let (start, end) = if forward {
        (0, frontier)
    } else {
        (span - frontier, span)
    };
    if coordinate < start {
        return 0;
    }
    if coordinate < end {
        return 255;
    }
    // Soft edge beyond the frontier.
    let soft_frontier = if forward { frontier } else { span - frontier };
    let offset = if forward {
        coordinate as i64 - soft_frontier as i64
    } else {
        soft_frontier as i64 - coordinate as i64
    };
    if offset < 0 || offset >= radius as i64 {
        return 0;
    }
    (255.0 * (1.0 - offset as f32 / radius.max(1) as f32)) as u8
}

/// Clip an animated layer against a static silhouette during its hold phase.
#[must_use]
pub fn clip_brush_to_silhouette(
    image: &RgbaImage,
    destination: (i64, i64),
    silhouette_layer: Option<SilhouetteLayerRef<'_>>,
    clip_progress: f32,
    source_direction: &str,
    silhouette_cache: &mut SilhouetteAlphaCache,
) -> RgbaImage {
    if clip_progress <= 0.0 {
        return image.clone();
    }
    let Some((silhouette_bbox, silhouette_image)) = silhouette_layer else {
        return image.clone();
    };
    let (width, height) = (image.width(), image.height());
    let sil_full_alpha = get_cached_silhouette_alpha(silhouette_cache, silhouette_image);

    let clamped_progress = clip_progress.clamp(0.0, 1.0);
    let wipe_factor = if clamped_progress < 1.0 {
        Some(build_wipe_mask(
            width,
            height,
            clamped_progress,
            source_direction,
        ))
    } else {
        None
    };

    compose_silhouette_alpha(
        image,
        destination,
        silhouette_bbox,
        &sil_full_alpha,
        wipe_factor.as_deref(),
    )
}

fn get_cached_silhouette_alpha(
    cache: &mut SilhouetteAlphaCache,
    silhouette_image: &RgbaImage,
) -> image::GrayImage {
    // Use dimensions + a tiny hash of the first pixel as the stable key
    // (Rust has no object identity; dimensions + content hash is deterministic).
    let key = silhouette_key(silhouette_image);
    if let Some((_, alpha)) = cache.get(&key) {
        return alpha.clone();
    }
    let mut alpha = image::GrayImage::new(silhouette_image.width(), silhouette_image.height());
    for (x, y, pixel) in silhouette_image.enumerate_pixels() {
        alpha.put_pixel(x, y, image::Luma([pixel[3]]));
    }
    if cache.len() >= SILHOUETTE_CACHE_LIMIT {
        // Evict one entry to stay bounded.
        if let Some(oldest) = cache.keys().next().copied() {
            cache.remove(&oldest);
        }
    }
    cache.insert(key, (silhouette_image.clone(), alpha.clone()));
    let _ = SILHOUETTE_CACHE_MAX_BYTES;
    alpha
}

fn silhouette_key(image: &RgbaImage) -> u64 {
    // Cheap deterministic fingerprint: dimensions + sample of pixel bytes.
    let mut hash: u64 = 0xcbf2_9ce4_8422_2325;
    for &byte in image.as_raw().iter().step_by(997) {
        hash ^= u64::from(byte);
        hash = hash.wrapping_mul(0x0000_0100_0000_01b3);
    }
    hash ^ (u64::from(image.width()) << 32 | u64::from(image.height()))
}

fn build_wipe_mask(width: u32, height: u32, progress: f32, direction: &str) -> Vec<f32> {
    let mut mask = vec![1.0_f32; (width * height) as usize];
    let idx = |x: u32, y: u32, w: u32| (y * w + x) as usize;
    match direction {
        "left" => {
            let wipe_width = (width as f32 * progress) as u32;
            for y in 0..height {
                for x in 0..wipe_width.min(width) {
                    mask[idx(x, y, width)] = 0.0;
                }
            }
        }
        "right" => {
            let wipe_width = (width as f32 * progress) as u32;
            for y in 0..height {
                for x in width.saturating_sub(wipe_width)..width {
                    mask[idx(x, y, width)] = 0.0;
                }
            }
        }
        "top" => {
            let wipe_height = (height as f32 * progress) as u32;
            for y in 0..wipe_height.min(height) {
                for x in 0..width {
                    mask[idx(x, y, width)] = 0.0;
                }
            }
        }
        _ => {
            let wipe_height = (height as f32 * progress) as u32;
            for y in height.saturating_sub(wipe_height)..height {
                for x in 0..width {
                    mask[idx(x, y, width)] = 0.0;
                }
            }
        }
    }
    mask
}

fn compose_silhouette_alpha(
    image: &RgbaImage,
    destination: (i64, i64),
    silhouette_bbox: (u32, u32, u32, u32),
    sil_full_alpha: &image::GrayImage,
    wipe_factor: Option<&[f32]>,
) -> RgbaImage {
    let (width, height) = (image.width(), image.height());
    let sil_w = sil_full_alpha.width() as i64;
    let sil_h = sil_full_alpha.height() as i64;
    let crop_left = destination.0 - i64::from(silhouette_bbox.0);
    let crop_top = destination.1 - i64::from(silhouette_bbox.1);

    let intersect_left = crop_left.max(0);
    let intersect_top = crop_top.max(0);
    let intersect_right = sil_w.min(crop_left + i64::from(width));
    let intersect_bottom = sil_h.min(crop_top + i64::from(height));

    let mut out = image.clone();
    if intersect_right > intersect_left && intersect_bottom > intersect_top {
        for sy in intersect_top..intersect_bottom {
            for sx in intersect_left..intersect_right {
                let dx = (sx - crop_left) as u32;
                let dy = (sy - crop_top) as u32;
                let current = image.get_pixel(dx, dy);
                let sil_alpha = sil_full_alpha.get_pixel(sx as u32, sy as u32)[0];
                let clipped = current[3].min(sil_alpha);
                let blended = match wipe_factor {
                    None => clipped,
                    Some(factor) => {
                        let w = factor[(dy * width + dx) as usize];
                        (f32::from(current[3]) * w + f32::from(clipped) * (1.0 - w)) as u8
                    }
                };
                out.put_pixel(
                    dx,
                    dy,
                    image::Rgba([current[0], current[1], current[2], blended]),
                );
            }
        }
    }
    out
}

/// Unwrap a silhouette payload: a [`RootLayerRecord`] yields its image.
#[must_use]
pub fn unwrap_silhouette_payload(record: &RootLayerRecord) -> RgbaImage {
    record.image.clone()
}

/// Re-export the layer-active helper for callers in the same crate.
pub use crate::taxonomy_compositor_cache_vo::is_layer_active_at_frame as layer_active_at_frame;

#[cfg(test)]
mod tests {
    use super::*;

    fn solid(width: u32, height: u32) -> RgbaImage {
        RgbaImage::from_fn(width, height, |_, _| image::Rgba([200, 100, 50, 255]))
    }

    #[test]
    fn brush_reveal_zero_progress_hides_layer() {
        let image = solid(10, 10);
        let out = apply_brush_reveal(&image, 0.0, "top", 16.0, None);
        assert_eq!(out.get_pixel(0, 0)[3], 0);
    }

    #[test]
    fn brush_reveal_full_progress_keeps_alpha() {
        let image = solid(10, 10);
        let out = apply_brush_reveal(&image, 1.0, "top", 16.0, None);
        assert_eq!(out.get_pixel(5, 5)[3], 255);
    }

    #[test]
    fn brush_reveal_half_progress_reveals_upper_half() {
        let image = solid(10, 10);
        let out = apply_brush_reveal(&image, 0.5, "top", 1.0, None);
        assert_eq!(out.get_pixel(5, 0)[3], 255);
        assert_eq!(out.get_pixel(5, 9)[3], 0);
    }

    #[test]
    fn clip_progress_zero_passes_through() {
        let image = solid(10, 10);
        let mut cache = SilhouetteAlphaCache::new();
        let sil = solid(10, 10);
        let out = clip_brush_to_silhouette(
            &image,
            (0, 0),
            Some(((0, 0, 10, 10), &sil)),
            0.0,
            "top",
            &mut cache,
        );
        assert_eq!(out.get_pixel(0, 0), image.get_pixel(0, 0));
    }

    #[test]
    fn manifest_clip_progress_full_after_end() {
        let layer = serde_json::json!({
            "visible_range": [0, 30],
            "clip_duration": 1.0
        });
        assert_eq!(manifest_clip_progress(&layer, 30, 30.0), 1.0);
        assert_eq!(manifest_clip_progress(&layer, 0, 30.0), 0.0);
    }
}
