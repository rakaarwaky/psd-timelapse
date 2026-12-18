//! Photoshop workspace chrome frame construction (window bars and panels).
//!
//! The `utility_photoshop_chrome.py` file does not exist in the Python
//! compositor (removed in #589/#578); this keeps the chrome vector-placed
//! planes `capabilities_design_mockup.py` built in one stateless home,
//! mirroring the plan inventory's `utility_photoshop_chrome` entry. Chrome
//! planes are *vector-placed*: toolbar, layers panel, options bar, and top
//! menu — flat colour rectangles sized from the output frame.

use image::RgbaImage;

use crate::taxonomy_compositor_constant::{CANVAS_COLOR, PANEL_COLOR};
use crate::taxonomy_compositor_scene_vo::{SceneLayer, SceneLayerKind};
use crate::taxonomy_design_mockup_vo::{FloatRect, PhotoshopChromeLayout};

/// Height of the top Photoshop menu bar in pixels.
pub const CHROME_HEIGHT: f32 = 32.0;
/// Height of the Photoshop options bar in pixels.
pub const CHROME_OPTIONS_BAR_HEIGHT: f32 = 28.0;
/// Width of the left Photoshop toolbar in pixels.
pub const CHROME_TOOLBAR_WIDTH: f32 = 64.0;
/// Width of the right Photoshop layers panel in pixels.
pub const CHROME_PANEL_WIDTH: f32 = 320.0;

/// Resolve the chrome layout for an output frame.
#[must_use]
pub fn chrome_layout(output_size: (u32, u32)) -> PhotoshopChromeLayout {
    let (w, h) = (output_size.0 as f32, output_size.1 as f32);
    let menu_bar = (0.0, 0.0, w, CHROME_HEIGHT);
    let options_bar = (
        0.0,
        CHROME_HEIGHT,
        w,
        CHROME_HEIGHT + CHROME_OPTIONS_BAR_HEIGHT,
    );
    let toolbar = (0.0, options_bar.3, CHROME_TOOLBAR_WIDTH, h);
    let layers_panel = (w - CHROME_PANEL_WIDTH, options_bar.3, w, h);
    let document_viewport = (toolbar.2, options_bar.3, layers_panel.0, h);
    PhotoshopChromeLayout {
        output_size,
        menu_bar,
        options_bar,
        toolbar,
        layers_panel,
        document_viewport,
    }
}

fn chrome_plane(layer_id: &str, name: &str, rect: FloatRect, fill: [u8; 4]) -> SceneLayer {
    let width = ((rect.2 - rect.0).max(1.0)) as u32;
    let height = ((rect.3 - rect.1).max(1.0)) as u32;
    let image = RgbaImage::from_fn(width, height, |_, _| image::Rgba(fill));
    let mut layer = SceneLayer::new(
        layer_id,
        name,
        SceneLayerKind::Canvas,
        format!("chrome-{layer_id}.png"),
    )
    .unwrap_or_else(|_| SceneLayer::default());
    layer.shared_image_data = Some(std::sync::Arc::new(image));
    layer
}

/// Build the chrome planes (menu, options, toolbar, layers panel) for an output frame.
#[must_use]
pub fn build_photoshop_chrome_planes(output_size: (u32, u32)) -> Vec<SceneLayer> {
    let layout = chrome_layout(output_size);
    vec![
        chrome_plane(
            "ps-chrome-menu",
            "Photoshop menu bar",
            layout.menu_bar,
            PANEL_COLOR,
        ),
        chrome_plane(
            "ps-chrome-options",
            "Photoshop options bar",
            layout.options_bar,
            CANVAS_COLOR,
        ),
        chrome_plane(
            "ps-chrome-toolbar",
            "Photoshop toolbar",
            layout.toolbar,
            PANEL_COLOR,
        ),
        chrome_plane(
            "ps-chrome-layers",
            "Photoshop layers panel",
            layout.layers_panel,
            PANEL_COLOR,
        ),
    ]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn chrome_layout_carves_viewport_interior() {
        let layout = chrome_layout((1080, 1920));
        assert!(layout.document_viewport.0 >= CHROME_TOOLBAR_WIDTH);
        assert!(layout.document_viewport.2 <= 1080.0 - CHROME_PANEL_WIDTH);
    }

    #[test]
    fn chrome_planes_have_rasters() {
        let planes = build_photoshop_chrome_planes((540, 960));
        assert_eq!(planes.len(), 4);
        for plane in &planes {
            assert!(plane.pixels_ref().is_some());
        }
    }
}
