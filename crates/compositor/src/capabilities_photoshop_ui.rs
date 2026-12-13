//! Photoshop workspace UI capability.
//!
//! Composes the stateless chrome, geometry, and layers utilities into the
//! vector-placed Photoshop workspace frame.

use crate::contract_compositor_protocol::IDesignMockupProtocol;
use crate::taxonomy_compositor_scene_vo::SceneLayer;
use crate::taxonomy_design_mockup_vo::{DesignMockupFrameRequest, FloatRect, SceneSpaceVO};
use crate::utility_photoshop_chrome::{build_photoshop_chrome_planes, chrome_layout};
use crate::utility_photoshop_layers::{build_layer_row, render_layer_row};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Photoshop chrome frames for the design-mockup scene.
#[derive(Debug, Default)]
pub struct CapabilitiesPhotoshopUI;

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl IDesignMockupProtocol for CapabilitiesPhotoshopUI {
    fn infer_scene_space(
        &self,
        layer_images: &crate::taxonomy_design_mockup_vo::LayerImageMap,
    ) -> SceneSpaceVO {
        if layer_images.is_empty() {
            return SceneSpaceVO::default();
        }
        let mut left = u32::MAX;
        let mut top = u32::MAX;
        let mut right = 0u32;
        let mut bottom = 0u32;
        for (bbox, _) in layer_images.values() {
            left = left.min(bbox.0);
            top = top.min(bbox.1);
            right = right.max(bbox.2);
            bottom = bottom.max(bbox.3);
        }
        SceneSpaceVO {
            size: (right.saturating_sub(left), bottom.saturating_sub(top)),
            origin: (left, top),
        }
    }

    fn map_layers(
        &self,
        _layer_images: &crate::taxonomy_design_mockup_vo::LayerImageMap,
        _manifest_layers: &[serde_json::Value],
        _canvas_size: (u32, u32),
        _texture_dir: &std::path::Path,
        _scene_origin: (u32, u32),
    ) -> Vec<SceneLayer> {
        Vec::new()
    }

    fn adaptive_safe_zone_transform(
        &self,
        _output_size: (u32, u32),
        _document_rect: (u32, u32, u32, u32),
        _layer_images: &crate::taxonomy_design_mockup_vo::LayerImageMap,
        _manifest_layers: &[serde_json::Value],
        document_safe_rect: (f32, f32, f32, f32),
        _document_viewport: (f32, f32, f32, f32),
    ) -> crate::taxonomy_compositor_vo::ScreenSpaceTransform {
        crate::taxonomy_compositor_vo::ScreenSpaceTransform {
            source_bounds: document_safe_rect,
            safe_rect: document_safe_rect,
            pixels_per_scene: 1.0,
        }
    }

    fn generate_design_mockup(
        &self,
        request: &DesignMockupFrameRequest,
    ) -> Result<Vec<SceneLayer>, crate::taxonomy_compositor_error::CompositorDomainError> {
        Ok(self.render_chrome(request.output_size))
    }

    fn load_psd_root_layers(
        &self,
        _psd_path: &std::path::Path,
    ) -> Result<
        crate::taxonomy_design_mockup_vo::LayerImageMap,
        crate::taxonomy_compositor_error::CompositorDomainError,
    > {
        Ok(std::collections::HashMap::new())
    }

    fn render_photoshop_chrome(&self, request: &DesignMockupFrameRequest) -> Vec<SceneLayer> {
        self.render_chrome(request.output_size)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CapabilitiesPhotoshopUI {
    /// Construct the capability.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Render the chrome planes for one request (menu, options, toolbar, panel).
    #[must_use]
    pub fn render_chrome(&self, output_size: (u32, u32)) -> Vec<SceneLayer> {
        build_photoshop_chrome_planes(output_size)
    }

    /// Return the document viewport rectangle the chrome carves out.
    #[must_use]
    pub fn document_viewport(&self, output_size: (u32, u32)) -> FloatRect {
        chrome_layout(output_size).document_viewport
    }

    /// Render the Layers-panel rows for `layer_names`.
    #[must_use]
    pub fn render_layer_rows(
        &self,
        output_size: (u32, u32),
        layer_names: &[String],
    ) -> Vec<image::RgbaImage> {
        let layout = chrome_layout(output_size);
        layer_names
            .iter()
            .enumerate()
            .map(|(index, name)| {
                let row_top = layout.layers_panel.1
                    + (index as f32) * crate::utility_photoshop_layers::LAYER_ROW_HEIGHT;
                let row = build_layer_row(
                    layout.layers_panel,
                    row_top,
                    index,
                    name.clone(),
                    [80, 140, 220, 255],
                    true,
                );
                render_layer_row(&row)
            })
            .collect()
    }
}
