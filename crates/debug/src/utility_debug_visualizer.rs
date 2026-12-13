//! Stateless debug rendering primitives for checkerboards, safe-area grids,
//! and contact sheets.
//!
//! Mirrors `modules/debug/src/utility_debug_visualizer.py`. Conforms to AES201 #5
//! by importing taxonomy modules only (known AES404 gap: retained in-crate per
//! migration plan §3/§9 and documented in `BACKLOG.md`).

use image::{DynamicImage, Rgb, RgbImage, Rgba, RgbaImage, imageops};
use psd_compositor::taxonomy_compositor_constant::{
    DEBUG_CENTER_CROSS, DEBUG_CHECKER_DARK, DEBUG_CHECKER_LIGHT, DEBUG_INK, DEBUG_INK_SOFT,
    DEBUG_OUTPUT_BORDER_WIDTH, DEBUG_PLATE_FILL, DEBUG_SAFE_AREA_GRID, DEBUG_SAFE_AREA_LINE,
    DEBUG_SHEET_BACKDROP, DOCUMENT_VIEWPORT_OUTLINE_COLOR, DOCUMENT_VIEWPORT_OUTLINE_WIDTH,
    SAFE_GRID_DIVISIONS,
};
use psd_compositor::taxonomy_design_mockup_vo::LayerImageMap;
use psd_shared::taxonomy_common_constant::FPS;

use crate::taxonomy_debug_error::DebugDomainError;
use crate::taxonomy_debug_vo::{DebugRect, SafeAreaRegionsVO, SceneBounds};

const REGION_LABEL_DEFAULT_OFFSET: (i32, i32) = (8, 8);
const DASH_STEP_PX: f32 = 18.0;

/// Compute combined bounding box `(width, height)` and top-left `(origin_x, origin_y)`
/// across extracted layers.
///
/// # Errors
///
/// Returns [`DebugDomainError::Validation`] if `layer_images` is empty.
pub fn infer_scene_bounds(layer_images: &LayerImageMap) -> Result<SceneBounds, DebugDomainError> {
    if layer_images.is_empty() {
        return Err(DebugDomainError::validation(
            "Cannot infer scene space without extracted layers",
        ));
    }
    let mut left = u32::MAX;
    let mut top = u32::MAX;
    let mut right = 0u32;
    let mut bottom = 0u32;
    for &(bbox, _) in layer_images.values() {
        left = left.min(bbox.0);
        top = top.min(bbox.1);
        right = right.max(bbox.2);
        bottom = bottom.max(bbox.3);
    }
    Ok((
        (right.saturating_sub(left), bottom.saturating_sub(top)),
        (left, top),
    ))
}

/// Create an opaque checkerboard debug surface for alpha visibility auditing.
#[must_use]
pub fn checkerboard(size: (u32, u32), tile_size: u32) -> RgbaImage {
    let tile = tile_size.max(1);
    let light = Rgba(DEBUG_CHECKER_LIGHT);
    let dark = Rgba(DEBUG_CHECKER_DARK);
    RgbaImage::from_fn(size.0, size.1, |x, y| {
        let tx = x / tile;
        let ty = y / tile;
        if (tx + ty) % 2 == 1 { dark } else { light }
    })
}

/// Draw safe areas, alignment grid, centre crosshair, and frame info onto `image`.
pub fn draw_safe_area_grid(
    image: &mut RgbaImage,
    regions: &SafeAreaRegionsVO,
    frame_index: usize,
    fps: f32,
) {
    let resolved_fps = if fps > 0.0 { fps } else { FPS as f32 };
    draw_output_regions(image, regions);
    draw_dashed_safe_bounds(image, regions.document_safe);
    draw_safe_grid_lines(image, regions.document_safe);
    draw_center_lines(image, regions.document_viewport);
    draw_region_labels(image, regions);
    draw_debug_info(image, frame_index, resolved_fps);
}

/// Combine keyframe snapshots into a horizontal contact sheet.
#[must_use]
pub fn render_debug_contact_sheet(
    frames: &[(usize, RgbaImage)],
    thumb_size: (u32, u32),
    label_height: u32,
) -> RgbImage {
    let backdrop = Rgb([
        DEBUG_SHEET_BACKDROP[0],
        DEBUG_SHEET_BACKDROP[1],
        DEBUG_SHEET_BACKDROP[2],
    ]);
    if frames.is_empty() || thumb_size.0 == 0 || thumb_size.1 == 0 {
        return RgbImage::from_pixel(100, 100, backdrop);
    }

    let count = frames.len() as u32;
    let sheet_width = thumb_size.0.saturating_mul(count);
    let sheet_height = thumb_size.1.saturating_add(label_height);
    let mut sheet = RgbImage::from_pixel(sheet_width, sheet_height, backdrop);

    for (index, (frame_index, frame_img)) in frames.iter().enumerate() {
        let idx = index as u32;
        let thumb = fit_thumbnail(frame_img, thumb_size);
        let x_offset = idx.saturating_mul(thumb_size.0);
        let left = x_offset + thumb_size.0.saturating_sub(thumb.width()) / 2;
        let top = label_height + thumb_size.1.saturating_sub(thumb.height()) / 2;
        paste_rgba_onto_rgb(&mut sheet, &thumb, left, top);

        let label = format!("frame {frame_index}");
        draw_text_rgb(
            &mut sheet,
            (x_offset + 8) as i32,
            9,
            &label,
            Rgb([DEBUG_INK[0], DEBUG_INK[1], DEBUG_INK[2]]),
        );
    }
    sheet
}

fn fit_thumbnail(image: &RgbaImage, max_size: (u32, u32)) -> RgbaImage {
    let (src_w, src_h) = image.dimensions();
    if src_w == 0 || src_h == 0 {
        return RgbaImage::new(1, 1);
    }
    let scale = (max_size.0 as f32 / src_w as f32)
        .min(max_size.1 as f32 / src_h as f32)
        .min(1.0);
    let target_w = ((src_w as f32 * scale).round() as u32).max(1);
    let target_h = ((src_h as f32 * scale).round() as u32).max(1);
    DynamicImage::ImageRgba8(image.clone())
        .resize_exact(target_w, target_h, imageops::FilterType::Lanczos3)
        .to_rgba8()
}

fn paste_rgba_onto_rgb(dst: &mut RgbImage, src: &RgbaImage, dst_x: u32, dst_y: u32) {
    let (dst_w, dst_h) = dst.dimensions();
    let (src_w, src_h) = src.dimensions();
    for sy in 0..src_h {
        let dy = dst_y + sy;
        if dy >= dst_h {
            break;
        }
        for sx in 0..src_w {
            let dx = dst_x + sx;
            if dx >= dst_w {
                break;
            }
            let p = src.get_pixel(sx, sy);
            let alpha = f32::from(p[3]) / 255.0;
            if alpha <= 0.0 {
                continue;
            }
            let bg = dst.get_pixel(dx, dy);
            let inv = 1.0 - alpha;
            let r = (f32::from(p[0]) * alpha + f32::from(bg[0]) * inv).round() as u8;
            let g = (f32::from(p[1]) * alpha + f32::from(bg[1]) * inv).round() as u8;
            let b = (f32::from(p[2]) * alpha + f32::from(bg[2]) * inv).round() as u8;
            dst.put_pixel(dx, dy, Rgb([r, g, b]));
        }
    }
}

fn draw_output_regions(image: &mut RgbaImage, regions: &SafeAreaRegionsVO) {
    stroke_rect(
        image,
        regions.output,
        DEBUG_INK,
        DEBUG_OUTPUT_BORDER_WIDTH as i32,
    );
    stroke_rect(
        image,
        regions.document_viewport,
        DOCUMENT_VIEWPORT_OUTLINE_COLOR,
        DOCUMENT_VIEWPORT_OUTLINE_WIDTH as i32,
    );
}

fn draw_dashed_safe_bounds(image: &mut RgbaImage, document_safe: DebugRect) {
    let (left, top, right, bottom) = document_safe;
    let corners = [
        (left as f32, top as f32),
        (right as f32, top as f32),
        (right as f32, bottom as f32),
        (left as f32, bottom as f32),
    ];
    for idx in 0..4 {
        draw_dashed_line(
            image,
            corners[idx],
            corners[(idx + 1) % 4],
            DEBUG_SAFE_AREA_LINE,
            3,
        );
    }
}

fn draw_safe_grid_lines(image: &mut RgbaImage, document_safe: DebugRect) {
    let (safe_left, safe_top, safe_right, safe_bottom) = document_safe;
    let width = (safe_right - safe_left) as f32;
    let height = (safe_bottom - safe_top) as f32;
    for division in 1..SAFE_GRID_DIVISIONS {
        let fraction = division as f32 / SAFE_GRID_DIVISIONS as f32;
        let x = safe_left as f32 + width * fraction;
        let y = safe_top as f32 + height * fraction;
        draw_dashed_line(
            image,
            (x, safe_top as f32),
            (x, safe_bottom as f32),
            DEBUG_SAFE_AREA_GRID,
            2,
        );
        draw_dashed_line(
            image,
            (safe_left as f32, y),
            (safe_right as f32, y),
            DEBUG_SAFE_AREA_GRID,
            2,
        );
    }
}

fn draw_center_lines(image: &mut RgbaImage, document: DebugRect) {
    let cx = (document.0 + document.2) as f32 / 2.0;
    let cy = (document.1 + document.3) as f32 / 2.0;
    draw_thick_line(
        image,
        (cx, document.1 as f32),
        (cx, document.3 as f32),
        DEBUG_CENTER_CROSS,
        5,
    );
    draw_thick_line(
        image,
        (document.0 as f32, cy),
        (document.2 as f32, cy),
        DEBUG_CENTER_CROSS,
        5,
    );
}

fn draw_region_labels(image: &mut RgbaImage, regions: &SafeAreaRegionsVO) {
    draw_region_label(
        image,
        regions.document_viewport,
        "DOCUMENT VIEWPORT",
        DOCUMENT_VIEWPORT_OUTLINE_COLOR,
        (10, 10),
    );
    draw_region_label(
        image,
        regions.document_safe,
        "DESIGN SAFE AREA",
        DEBUG_SAFE_AREA_LINE,
        (10, 48),
    );
}

fn draw_region_label(
    image: &mut RgbaImage,
    rect: DebugRect,
    label: &str,
    color: [u8; 4],
    offset: (i32, i32),
) {
    let offset = if offset == (0, 0) {
        REGION_LABEL_DEFAULT_OFFSET
    } else {
        offset
    };
    let left = rect.0 + offset.0;
    let top = rect.1 + offset.1;
    let label_width = ((label.len() as i32) * 8 + 22).max(120);
    let label_height = 28;
    let plate = (left, top, left + label_width, top + label_height);
    fill_rect(image, plate, DEBUG_PLATE_FILL);
    stroke_rect(image, plate, color, 2);
    draw_text_rgba(image, left + 10, top + 10, label, color);
}

fn draw_debug_info(image: &mut RgbaImage, frame_index: usize, fps: f32) {
    let seconds = frame_index as f32 / fps.max(1.0);
    let label =
        format!("DESIGN MOCKUP DEBUG | frame {frame_index} | {seconds:.2}s | safe-area grid");
    let plate = (16, 16, 610, 56);
    fill_rect(image, plate, DEBUG_PLATE_FILL);
    stroke_rect(image, plate, DEBUG_INK_SOFT, 2);
    draw_text_rgba(image, 26, 32, &label, DEBUG_INK);
}

fn blend_pixel(image: &mut RgbaImage, x: i32, y: i32, color: [u8; 4]) {
    if x < 0 || y < 0 {
        return;
    }
    let (w, h) = image.dimensions();
    let ux = x as u32;
    let uy = y as u32;
    if ux >= w || uy >= h {
        return;
    }
    let alpha = f32::from(color[3]) / 255.0;
    if alpha <= 0.0 {
        return;
    }
    if alpha >= 1.0 {
        image.put_pixel(ux, uy, Rgba(color));
        return;
    }
    let bg = image.get_pixel(ux, uy);
    let inv = 1.0 - alpha;
    let r = (f32::from(color[0]) * alpha + f32::from(bg[0]) * inv).round() as u8;
    let g = (f32::from(color[1]) * alpha + f32::from(bg[1]) * inv).round() as u8;
    let b = (f32::from(color[2]) * alpha + f32::from(bg[2]) * inv).round() as u8;
    let a = (f32::from(color[3]) + f32::from(bg[3]) * inv)
        .min(255.0)
        .round() as u8;
    image.put_pixel(ux, uy, Rgba([r, g, b, a]));
}

fn fill_rect(image: &mut RgbaImage, rect: DebugRect, color: [u8; 4]) {
    let (w, h) = image.dimensions();
    let x0 = rect.0.max(0);
    let y0 = rect.1.max(0);
    let x1 = rect.2.min(w as i32);
    let y1 = rect.3.min(h as i32);
    for y in y0..y1 {
        for x in x0..x1 {
            blend_pixel(image, x, y, color);
        }
    }
}

fn stroke_rect(image: &mut RgbaImage, rect: DebugRect, color: [u8; 4], width: i32) {
    let t = width.max(1);
    let (l, t_y, r, b) = rect;
    fill_rect(image, (l, t_y, r, t_y + t), color);
    fill_rect(image, (l, b - t, r, b), color);
    fill_rect(image, (l, t_y + t, l + t, b - t), color);
    fill_rect(image, (r - t, t_y + t, r, b - t), color);
}

fn draw_dashed_line(
    image: &mut RgbaImage,
    start: (f32, f32),
    end: (f32, f32),
    color: [u8; 4],
    width: i32,
) {
    let distance = (end.0 - start.0).abs().max((end.1 - start.1).abs());
    let steps = (distance / DASH_STEP_PX).round().max(1.0) as usize;
    let mut idx = 0usize;
    while idx < steps {
        let s = idx as f32 / steps as f32;
        let e = ((idx + 1) as f32 / steps as f32).min(1.0);
        let p0 = (
            start.0 + (end.0 - start.0) * s,
            start.1 + (end.1 - start.1) * s,
        );
        let p1 = (
            start.0 + (end.0 - start.0) * e,
            start.1 + (end.1 - start.1) * e,
        );
        draw_thick_line(image, p0, p1, color, width);
        idx += 2;
    }
}

fn draw_thick_line(
    image: &mut RgbaImage,
    start: (f32, f32),
    end: (f32, f32),
    color: [u8; 4],
    width: i32,
) {
    let dx = end.0 - start.0;
    let dy = end.1 - start.1;
    let steps = dx.abs().max(dy.abs()).ceil().max(1.0) as i32;
    let half = (width.max(1) - 1) / 2;
    for step in 0..=steps {
        let t = step as f32 / steps as f32;
        let cx = (start.0 + dx * t).round() as i32;
        let cy = (start.1 + dy * t).round() as i32;
        for oy in -half..=half {
            for ox in -half..=half {
                blend_pixel(image, cx + ox, cy + oy, color);
            }
        }
    }
}

fn draw_text_rgba(image: &mut RgbaImage, x: i32, y: i32, text: &str, color: [u8; 4]) {
    let mut cursor_x = x;
    for ch in text.chars() {
        let glyph = glyph_5x7(ch);
        for (row_idx, row_bits) in glyph.iter().enumerate() {
            for col_idx in 0..5 {
                if (row_bits >> (4 - col_idx)) & 1 == 1 {
                    blend_pixel(image, cursor_x + col_idx, y + row_idx as i32, color);
                }
            }
        }
        cursor_x += 6;
    }
}

fn draw_text_rgb(image: &mut RgbImage, x: i32, y: i32, text: &str, color: Rgb<u8>) {
    let (w, h) = image.dimensions();
    let mut cursor_x = x;
    for ch in text.chars() {
        let glyph = glyph_5x7(ch);
        for (row_idx, row_bits) in glyph.iter().enumerate() {
            for col_idx in 0..5 {
                if (row_bits >> (4 - col_idx)) & 1 == 1 {
                    let px = cursor_x + col_idx;
                    let py = y + row_idx as i32;
                    if px >= 0 && py >= 0 && (px as u32) < w && (py as u32) < h {
                        image.put_pixel(px as u32, py as u32, color);
                    }
                }
            }
        }
        cursor_x += 6;
    }
}

/// Compact 5x7 bitmap glyph table for diagnostic overlays.
fn glyph_5x7(ch: char) -> [u8; 7] {
    match ch.to_ascii_uppercase() {
        'A' => [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
        'B' => [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E],
        'C' => [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E],
        'D' => [0x1C, 0x12, 0x11, 0x11, 0x11, 0x12, 0x1C],
        'E' => [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
        'F' => [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
        'G' => [0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0E],
        'H' => [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
        'I' => [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
        'J' => [0x07, 0x02, 0x02, 0x02, 0x12, 0x12, 0x0C],
        'K' => [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11],
        'L' => [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
        'M' => [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11],
        'N' => [0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11],
        'O' => [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
        'P' => [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
        'Q' => [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D],
        'R' => [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
        'S' => [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E],
        'T' => [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
        'U' => [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
        'V' => [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04],
        'W' => [0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11],
        'X' => [0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11],
        'Y' => [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
        'Z' => [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
        '0' => [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
        '1' => [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
        '2' => [0x0E, 0x11, 0x01, 0x02, 0x04, 0x08, 0x1F],
        '3' => [0x1E, 0x01, 0x01, 0x0E, 0x01, 0x01, 0x1E],
        '4' => [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02],
        '5' => [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
        '6' => [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E],
        '7' => [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08],
        '8' => [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E],
        '9' => [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C],
        '|' => [0x04, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
        '-' => [0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00],
        '.' => [0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C],
        ':' => [0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00],
        _ => [0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00],
    }
}
