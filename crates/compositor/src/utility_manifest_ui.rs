//! Stateless manifest UI drawing helpers.
//!
//! Mirrors `modules/compositor/src/utility_manifest_ui.py`: resolves the
//! moving brush ring's size and frontier position, and composites the macOS
//! cursor asset at the active drag position.
//!
//! Utility files import taxonomy only (AES201 scope #5); the caller injects
//! any cross-utility numeric reader, matching the Python `as_float` parameter
//! shape.

use std::path::Path;

use image::{Rgba, RgbaImage};
use psd_shared::taxonomy_common_vo::as_float;
use serde_json::Value;

use crate::taxonomy_compositor_cache_vo::select_keyframe_at_frame;
use crate::taxonomy_compositor_constant::{
    BRUSH_MIN_RADIUS, BRUSH_OBJECT_RADIUS_SCALE, MOUSE_POINTER_HOTSPOT, MOUSE_POINTER_SIZE,
};
use crate::taxonomy_compositor_error::CompositorError;

/// Return the active brush tool size for the moving ring.
#[must_use]
pub fn manifest_brush_size(animator_layer: &Value, frame_index: usize) -> f32 {
    let raw_keyframes = animator_layer.get("brush_keyframes");
    let Some(keyframes) = raw_keyframes.and_then(Value::as_array) else {
        return 10.0;
    };
    if keyframes.is_empty() {
        return 10.0;
    }
    let selected = select_keyframe_at_frame(keyframes, frame_index).unwrap_or(&keyframes[0]);
    as_float(selected.get("size"), 10.0).max(2.0)
}

/// Scale the brush ring to the artwork, never below the tool size.
#[must_use]
pub fn brush_cursor_radius(image_size: (u32, u32), brush_size: f32) -> f32 {
    let object_radius = image_size.0.max(image_size.1) as f32 * BRUSH_OBJECT_RADIUS_SCALE;
    let tool_radius = brush_size.max(2.0) / 2.0;
    object_radius.max(tool_radius).max(BRUSH_MIN_RADIUS)
}

fn brush_local_position(width: f32, height: f32, progress: f32, direction: &str) -> (f32, f32) {
    let normalized_progress = progress.clamp(0.0, 1.0);
    let mut local_x = width * normalized_progress;
    let mut local_y = height / 2.0;
    match direction {
        "right" => local_x = width * (1.0 - normalized_progress),
        "top" => {
            local_x = width / 2.0;
            local_y = height * normalized_progress;
        }
        "bottom" => {
            local_x = width / 2.0;
            local_y = height * (1.0 - normalized_progress);
        }
        _ => {}
    }
    (local_x, local_y)
}

/// Return the brush-ring position at the reveal frontier.
#[must_use]
pub fn brush_cursor_position(
    destination: (i32, i32),
    image_size: (u32, u32),
    progress: f32,
    source_direction: &str,
    motion: &str,
) -> (f32, f32) {
    let (width, height) = (image_size.0 as f32, image_size.1 as f32);
    let direction = if source_direction.is_empty() {
        if motion.eq_ignore_ascii_case("vertical") {
            "top"
        } else {
            "left"
        }
    } else {
        source_direction
    }
    .to_lowercase();
    let (local_x, local_y) = brush_local_position(width, height, progress, &direction);
    (
        destination.0 as f32 + local_x,
        destination.1 as f32 + local_y,
    )
}

/// Load the macOS cursor asset (resized to the pointer tile) once per call.
///
/// The cursor asset is a required interaction asset; a missing asset returns
/// a capability-owned error naming the missing path (mirrors the Python
/// `CompositorError`).
pub fn load_mouse_cursor(assets_dir: &Path) -> Result<RgbaImage, CompositorError> {
    let cursor_path = assets_dir.join("macos_cursor.png");
    if !cursor_path.is_file() {
        return Err(CompositorError::new(format!(
            "Required interaction asset missing: {}",
            cursor_path.display()
        )));
    }
    let image = image::open(&cursor_path)
        .map_err(|err| CompositorError::new(format!("Cursor asset unreadable: {err}")))?
        .to_rgba8();
    Ok(image::imageops::resize(
        &image,
        MOUSE_POINTER_SIZE as u32,
        MOUSE_POINTER_SIZE as u32,
        image::imageops::FilterType::Lanczos3,
    ))
}

/// Draw the macOS pointer asset at the active drag position.
pub fn draw_mouse_pointer_ui(canvas: &mut RgbaImage, x: f32, y: f32, cursor: &RgbaImage) {
    let dest_x = x.round() as i64 - MOUSE_POINTER_HOTSPOT.0 as i64;
    let dest_y = y.round() as i64 - MOUSE_POINTER_HOTSPOT.1 as i64;
    image::imageops::overlay(canvas, cursor, dest_x, dest_y);
}

/// Draw a brush ring outline of `radius` at `(center_x, center_y)` in `ink`.
pub fn draw_brush_ring(canvas: &mut RgbaImage, center: (f32, f32), radius: f32, ink: [u8; 4]) {
    let color = Rgba(ink);
    let (cx, cy) = (center.0, center.1);
    let steps = ((radius * 8.0) as u32).max(32);
    for step in 0..steps {
        let angle = std::f32::consts::TAU * step as f32 / steps as f32;
        let x = (cx + radius * angle.cos()).round() as i64;
        let y = (cy + radius * angle.sin()).round() as i64;
        if x >= 0 && y >= 0 && (x as u32) < canvas.width() && (y as u32) < canvas.height() {
            canvas.put_pixel(x as u32, y as u32, color);
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn brush_cursor_radius_never_below_minimum() {
        assert_eq!(brush_cursor_radius((1, 1), 2.0), BRUSH_MIN_RADIUS);
    }

    #[test]
    fn brush_cursor_position_left_starts_at_origin_center() {
        let (x, y) = brush_cursor_position((10, 20), (100, 50), 0.0, "left", "horizontal");
        assert_eq!(x, 10.0);
        assert_eq!(y, 45.0);
    }

    #[test]
    fn brush_cursor_position_top_moves_down() {
        let (x, y) = brush_cursor_position((0, 0), (100, 50), 0.5, "top", "vertical");
        assert_eq!(x, 50.0);
        assert_eq!(y, 25.0);
    }

    #[test]
    fn manifest_brush_size_defaults_without_keyframes() {
        let layer = serde_json::json!({});
        assert_eq!(manifest_brush_size(&layer, 0), 10.0);
    }

    #[test]
    fn draw_brush_ring_stays_in_bounds() {
        let mut canvas = RgbaImage::new(50, 50);
        draw_brush_ring(&mut canvas, (25.0, 25.0), 5.0, [255, 0, 0, 255]);
        assert!(canvas.pixels().any(|p| p[3] > 0));
    }
}
