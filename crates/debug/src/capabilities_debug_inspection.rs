//! Debug capability: assemble and rasterize visual-debug frames (ARCH S1).
//!
//! Mirrors `modules/debug/src/capabilities_debug_inspection.py`. Turns mapped
//! scene layers plus a camera state into one `SceneFrame`, rasterizes it with
//! the injected `IRasterizerProtocol`, and draws the safe-area audit on top.

use std::fs;
use std::path::Path;
use std::sync::Arc;

use image::imageops;
use psd_compositor::contract_compositor_protocol::IRasterizerProtocol;
use psd_compositor::taxonomy_compositor_constant::{DOCUMENT_SAFE_INSET_PX, TILE_SIZE};
use psd_compositor::taxonomy_compositor_error::CompositorDomainError;
use psd_compositor::taxonomy_compositor_scene_vo::SceneFrame;
use psd_compositor::utility_photoshop_chrome::chrome_layout;
use psd_compositor::utility_photoshop_geometry::inset_rect;
use psd_compositor::utility_texture_registry::{peek_texture, with_inline_pixels};
use psd_shared::taxonomy_common_vo::FilePath;

use crate::contract_debug_protocol::IDebugInspectionProtocol;
use crate::taxonomy_debug_error::DebugDomainError;
use crate::taxonomy_debug_vo::{DebugCursorFrameRequestVO, DebugFrameRequestVO, SafeAreaRegionsVO};
use crate::utility_debug_visualizer::{checkerboard, draw_safe_area_grid};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Renders the diagnostic frames the debug surfaces request.
pub struct CapabilitiesDebugInspection {
    rasterizer: Arc<dyn IRasterizerProtocol>,
}

impl CapabilitiesDebugInspection {
    /// Construct a new inspection capability backed by `rasterizer`.
    #[must_use]
    pub fn new(rasterizer: Arc<dyn IRasterizerProtocol>) -> Self {
        Self { rasterizer }
    }
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl IDebugInspectionProtocol for CapabilitiesDebugInspection {
    fn compose_debug_frame(
        &self,
        request: &DebugFrameRequestVO,
    ) -> Result<FilePath, DebugDomainError> {
        let inline_layers = with_inline_pixels(&request.layers);
        let scene_frame = SceneFrame::new(
            inline_layers,
            request.camera,
            request.output_size,
            request.frame_index as u32,
        )
        .map_err(CompositorDomainError::from)?;

        let mut output = checkerboard(request.output_size, TILE_SIZE as u32);
        let rasterized = self
            .rasterizer
            .rasterize(&scene_frame)
            .map_err(DebugDomainError::Rasterizer)?;
        imageops::overlay(&mut output, &rasterized, 0, 0);

        let regions = compute_safe_area_regions(request.output_size);
        draw_safe_area_grid(&mut output, &regions, request.frame_index, request.fps);

        ensure_parent_dir(request.output_path.as_ref())?;
        output.save(request.output_path.as_ref())?;
        Ok(request.output_path.clone())
    }

    fn compose_cursor_frame(
        &self,
        request: &DebugCursorFrameRequestVO,
    ) -> Result<FilePath, DebugDomainError> {
        let mut output = checkerboard(request.output_size, TILE_SIZE as u32);
        if let Some(cursor_path) = &request.cursor_path {
            let overlay_path = Path::new(&cursor_path.value);
            let overlay = if let Some(cached) = peek_texture(&cursor_path.value) {
                Some(cached)
            } else if overlay_path.is_file() {
                Some(image::open(overlay_path)?.to_rgba8())
            } else {
                None
            };

            if let Some(overlay_img) = overlay {
                imageops::overlay(&mut output, &overlay_img, 0, 0);
            } else {
                tracing::warn!(
                    path = %overlay_path.display(),
                    "cursor overlay is missing and not in the texture registry; compositing with no overlay"
                );
            }
        }
        ensure_parent_dir(request.output_path.as_ref())?;
        output.save(request.output_path.as_ref())?;
        Ok(request.output_path.clone())
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

fn compute_safe_area_regions(output_size: (u32, u32)) -> SafeAreaRegionsVO {
    let layout = chrome_layout(output_size);
    let doc_vp = layout.document_viewport;
    let doc_safe = inset_rect(doc_vp, DOCUMENT_SAFE_INSET_PX as f32);
    SafeAreaRegionsVO {
        output: (0, 0, output_size.0 as i32, output_size.1 as i32),
        document_viewport: (
            doc_vp.0.round() as i32,
            doc_vp.1.round() as i32,
            doc_vp.2.round() as i32,
            doc_vp.3.round() as i32,
        ),
        document_safe: (
            doc_safe.0.round() as i32,
            doc_safe.1.round() as i32,
            doc_safe.2.round() as i32,
            doc_safe.3.round() as i32,
        ),
    }
}

fn ensure_parent_dir(path: &Path) -> Result<(), DebugDomainError> {
    if let Some(parent) = path.parent()
        && !parent.as_os_str().is_empty()
    {
        fs::create_dir_all(parent)?;
    }
    Ok(())
}
