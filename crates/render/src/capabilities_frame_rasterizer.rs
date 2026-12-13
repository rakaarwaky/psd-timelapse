//! Frame rasterizer capability for `SceneFrame` to raw RGBA bytes conversion.
//!
//! Mirrors `modules/renderer/src/capabilities_frame_rasterizer.py`.

use std::sync::Arc;

use psd_compositor::taxonomy_compositor_scene_vo::{SceneFrame, SurfaceImageResolver};

use crate::contract_renderer_protocol::IFrameRasterizerProtocol;
use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_vo::{FrameBufferBytesVO, accumulate_rgba_linear_light};
use crate::utility_camera_relative_motion_blur::interpolate_scene_frame;
use crate::utility_gpu_rasterizer::{
    release_gpu_pipeline, render_batch_accumulated_gpu, render_batch_gpu, render_frame_gpu,
    render_interp_gpu,
};

// ─── Block 1: Module Declaration ───

/// Rasterize composed `SceneFrame`s into raw RGBA buffers.
pub struct CapabilitiesFrameRasterizer {
    surface_resolver: Option<Arc<dyn SurfaceImageResolver>>,
    use_gpu: bool,
}

// ─── Block 2: Module Contract ───

impl IFrameRasterizerProtocol for CapabilitiesFrameRasterizer {
    fn rasterize(&self, scene_frame: &SceneFrame) -> Result<FrameBufferBytesVO, RendererError> {
        let canvas = render_frame_gpu(scene_frame, self.resolver_ref())?;
        Self::finalize_canvas(canvas, scene_frame)
    }

    fn rasterize_batch(
        &self,
        scene_frames: &[SceneFrame],
    ) -> Result<Vec<FrameBufferBytesVO>, RendererError> {
        if scene_frames.is_empty() {
            return Ok(Vec::new());
        }
        let images = render_batch_gpu(scene_frames, self.resolver_ref())?;
        images
            .into_iter()
            .zip(scene_frames.iter())
            .map(|(img, sf)| Self::finalize_canvas(img, sf))
            .collect()
    }

    fn rasterize_interp(
        &self,
        start_frame: &SceneFrame,
        end_frame: &SceneFrame,
        progress: f32,
    ) -> Result<FrameBufferBytesVO, RendererError> {
        let canvas = if self.use_gpu {
            render_interp_gpu(start_frame, end_frame, progress, self.resolver_ref())?
        } else {
            let interp = interpolate_scene_frame(start_frame, end_frame, progress);
            render_frame_gpu(&interp, self.resolver_ref())?
        };
        Self::finalize_canvas(canvas, end_frame)
    }

    fn rasterize_batch_accumulated(
        &self,
        scene_frames: &[SceneFrame],
        weights: &[f32],
    ) -> Result<FrameBufferBytesVO, RendererError> {
        let first = scene_frames.first().ok_or_else(|| {
            RendererError::Rasterization(
                "rasterize_batch_accumulated requires at least one frame".to_owned(),
            )
        })?;
        let (width, height) = (first.output_size.0 as usize, first.output_size.1 as usize);
        if self.use_gpu {
            let canvas = render_batch_accumulated_gpu(scene_frames, weights, self.resolver_ref())?;
            return FrameBufferBytesVO::new(
                canvas.into_raw(),
                width,
                height,
                first.frame_index as usize,
            );
        }

        let bufs = self.rasterize_batch(scene_frames)?;
        let slices: Vec<&[u8]> = bufs.iter().map(|b| b.data.as_slice()).collect();
        let accumulated = accumulate_rgba_linear_light(&slices, weights, width, height)?;
        FrameBufferBytesVO::new(accumulated, width, height, first.frame_index as usize)
    }

    fn release(&self) {
        release_gpu_pipeline();
    }
}

// ─── Block 3: Module Helpers ───

impl Default for CapabilitiesFrameRasterizer {
    fn default() -> Self {
        Self::new(None, true)
    }
}

impl CapabilitiesFrameRasterizer {
    /// Create a frame rasterizer with an optional shared `SurfaceImageResolver`.
    #[must_use]
    pub fn new(surface_resolver: Option<Arc<dyn SurfaceImageResolver>>, use_gpu: bool) -> Self {
        Self {
            surface_resolver,
            use_gpu,
        }
    }

    fn resolver_ref(&self) -> Option<&dyn SurfaceImageResolver> {
        self.surface_resolver.as_deref()
    }

    fn finalize_canvas(
        canvas: image::RgbaImage,
        scene_frame: &SceneFrame,
    ) -> Result<FrameBufferBytesVO, RendererError> {
        let width = canvas.width() as usize;
        let height = canvas.height() as usize;
        FrameBufferBytesVO::new(
            canvas.into_raw(),
            width,
            height,
            scene_frame.frame_index as usize,
        )
    }
}
