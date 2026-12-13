//! Layer-panel row construction for the Photoshop chrome (rows, thumbnails,
//! visibility toggles).
//!
//! The `utility_photoshop_layers.py` file does not exist in the Python
//! compositor (removed in #589/#578); this keeps the Layers-panel row math
//! that `capabilities_design_mockup.py` computed inline in one stateless
//! home, mirroring the plan inventory's `utility_photoshop_layers` entry.

use image::RgbaImage;

use crate::taxonomy_compositor_constant::DEBUG_PLATE_FILL;
use crate::taxonomy_design_mockup_vo::{FloatRect, PhotoshopLayerRow};

/// Row height in pixels for the Layers panel.
pub const LAYER_ROW_HEIGHT: f32 = 28.0;
/// Swatch size in pixels.
pub const LAYER_SWATCH_SIZE: f32 = 18.0;
/// Left padding inside a row.
pub const LAYER_ROW_PADDING: f32 = 6.0;

/// Build one panel row for layer `index` inside `panel`, starting at `row_top`.
#[must_use]
pub fn build_layer_row(
    panel: FloatRect,
    row_top: f32,
    index: usize,
    display_name: String,
    swatch: [u8; 4],
    visible: bool,
) -> PhotoshopLayerRow {
    let _ = index;
    PhotoshopLayerRow {
        rect: (
            panel.0,
            row_top,
            panel.2,
            (row_top + LAYER_ROW_HEIGHT).min(panel.3),
        ),
        display_name,
        swatch,
        visible,
    }
}

/// Lay out `count` rows starting at `first_row_top`, returning one rectangle per row.
#[must_use]
pub fn layer_row_rects(panel: FloatRect, first_row_top: f32, count: usize) -> Vec<FloatRect> {
    (0..count)
        .map(|i| {
            let top = first_row_top + i as f32 * LAYER_ROW_HEIGHT;
            (panel.0, top, panel.2, (top + LAYER_ROW_HEIGHT).min(panel.3))
        })
        .collect()
}

/// Thumbnail swatch rectangle inside a row (left padded).
#[must_use]
pub fn swatch_rect(row: FloatRect) -> FloatRect {
    let left = row.0 + LAYER_ROW_PADDING;
    let top = row.1 + (row.3 - row.1 - LAYER_SWATCH_SIZE).max(0.0) / 2.0;
    (left, top, left + LAYER_SWATCH_SIZE, top + LAYER_SWATCH_SIZE)
}

/// Rasterize one panel row as a small placeholder image: plate fill with a
/// thumbnail swatch at the left.
#[must_use]
pub fn render_layer_row(row: &PhotoshopLayerRow) -> RgbaImage {
    let width = ((row.rect.2 - row.rect.0).max(1.0)) as u32;
    let height = ((row.rect.3 - row.rect.1).max(1.0)) as u32;
    let mut image = RgbaImage::from_fn(width, height, |_, _| image::Rgba(DEBUG_PLATE_FILL));
    let swatch = swatch_rect(row.rect);
    let sx0 = (swatch.0 - row.rect.0).max(0.0) as u32;
    let sy0 = (swatch.1 - row.rect.1).max(0.0) as u32;
    let sx1 = ((swatch.2 - row.rect.0).max(0.0) as u32).min(width);
    let sy1 = ((swatch.3 - row.rect.1).max(0.0) as u32).min(height);
    for y in sy0..sy1 {
        for x in sx0..sx1 {
            image.put_pixel(x, y, image::Rgba(row.swatch));
        }
    }
    image
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn layer_rows_stack_downwards() {
        let rects = layer_row_rects((10.0, 0.0, 200.0, 300.0), 20.0, 3);
        assert_eq!(rects.len(), 3);
        assert_eq!(rects[0].1, 20.0);
        assert_eq!(rects[1].1, 20.0 + LAYER_ROW_HEIGHT);
    }

    #[test]
    fn render_layer_row_paints_swatch() {
        let row = build_layer_row(
            (0.0, 0.0, 200.0, 28.0),
            0.0,
            0,
            "Layer 1".to_owned(),
            [200, 50, 50, 255],
            true,
        );
        let image = render_layer_row(&row);
        assert_eq!(image.dimensions(), (200, 28));
        // The swatch area at the left is painted with the row swatch.
        assert_eq!(image.get_pixel(8, 14), &image::Rgba([200, 50, 50, 255]));
    }
}
