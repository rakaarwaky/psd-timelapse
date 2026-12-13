//! Interaction-UI sprite compositing value objects for Render.
//!
//! Uses `InteractionSpriteVO` re-exported from `psd_compositor` (§5 step 4)
//! to composite cursor and brush-ring sprites onto the rendered output canvas.

use crate::taxonomy_renderer_vo::InteractionSpriteVO;

/// Positioned UI sprite quad ready for compositing.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct UiCompositeQuadVO {
    /// Top-left destination X in output pixels.
    pub x: i32,
    /// Top-left destination Y in output pixels.
    pub y: i32,
    /// Sprite width in pixels.
    pub width: u32,
    /// Sprite height in pixels.
    pub height: u32,
}

/// Alpha-blend a small RGBA `sprite` onto `canvas` centered at `(cx, cy)`.
pub fn blit_sprite_centered(
    canvas: &mut image::RgbaImage,
    sprite: &image::RgbaImage,
    cx: f32,
    cy: f32,
) {
    let origin_x = (cx - sprite.width() as f32 * 0.5).round() as i32;
    let origin_y = (cy - sprite.height() as f32 * 0.5).round() as i32;
    let cw = canvas.width() as i32;
    let ch = canvas.height() as i32;

    for sy in 0..sprite.height() {
        let dy = origin_y + sy as i32;
        if dy < 0 || dy >= ch {
            continue;
        }
        for sx in 0..sprite.width() {
            let dx = origin_x + sx as i32;
            if dx < 0 || dx >= cw {
                continue;
            }
            let src = sprite.get_pixel(sx, sy);
            let sa = f32::from(src[3]) / 255.0;
            if sa <= 0.0 {
                continue;
            }
            let dst = canvas.get_pixel_mut(dx as u32, dy as u32);
            let da = f32::from(dst[3]) / 255.0;
            let out_a = sa + da * (1.0 - sa);
            if out_a <= 0.0 {
                continue;
            }
            for c in 0..3 {
                let sc = f32::from(src[c]) / 255.0;
                let dc = f32::from(dst[c]) / 255.0;
                let out_c = (sc * sa + dc * da * (1.0 - sa)) / out_a;
                dst[c] = (out_c * 255.0).round().clamp(0.0, 255.0) as u8;
            }
            dst[3] = (out_a * 255.0).round().clamp(0.0, 255.0) as u8;
        }
    }
}

/// Composite cursor and brush sprites from an `InteractionSpriteVO` onto `canvas`.
pub fn composite_interaction_sprites(canvas: &mut image::RgbaImage, sprites: &InteractionSpriteVO) {
    if let Some(ref brush) = sprites.brush_image {
        blit_sprite_centered(
            canvas,
            brush,
            sprites.brush_position.0,
            sprites.brush_position.1,
        );
    }
    if let Some(ref cursor) = sprites.cursor_image {
        blit_sprite_centered(
            canvas,
            cursor,
            sprites.cursor_position.0,
            sprites.cursor_position.1,
        );
    }
}
