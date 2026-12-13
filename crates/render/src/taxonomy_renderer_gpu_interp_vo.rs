//! Interpolated-shutter batch value objects for motion-blur sub-samples.
//!
//! Mirrors `modules/renderer/src/taxonomy_renderer_gpu_interp_vo.py`.

use psd_compositor::taxonomy_compositor_scene_vo::{SceneFrame, SceneLayer};

use crate::taxonomy_renderer_vo::{
    Mat4, layer_model_matrix_mat4, lerp_model_matrix_mat4, look_at_mat4, mat4_mul, perspective_mat4,
};

/// One interpolated shutter sub-sample between two `SceneFrame`s.
#[derive(Debug, Clone)]
pub struct GpuInterpSampleVO {
    /// Start frame of the shutter interval.
    pub start_frame: SceneFrame,
    /// End frame of the shutter interval.
    pub end_frame: SceneFrame,
    /// Interpolation factor in `[0.0, 1.0]`.
    pub progress: f32,
}

/// Batch of interpolated shutter sub-samples with weights.
#[derive(Debug, Clone)]
pub struct GpuInterpBatchVO {
    /// Sub-samples to rasterize.
    pub samples: Vec<GpuInterpSampleVO>,
    /// Linear-light blend weights matching `samples`.
    pub weights: Vec<f32>,
}

/// Interpolate the `projection * view` matrix between two frames at `progress`.
#[must_use]
pub fn lerp_view_projection(start: &SceneFrame, end: &SceneFrame, progress: f32) -> Mat4 {
    let t = progress.clamp(0.0, 1.0);
    let start_size = (start.output_size.0 as usize, start.output_size.1 as usize);
    let end_size = (end.output_size.0 as usize, end.output_size.1 as usize);
    let start_pv = mat4_mul(
        &perspective_mat4(&start.camera, start_size),
        &look_at_mat4(&start.camera),
    );
    let end_pv = mat4_mul(
        &perspective_mat4(&end.camera, end_size),
        &look_at_mat4(&end.camera),
    );
    lerp_model_matrix_mat4(&start_pv, &end_pv, t)
}

/// Interpolate a layer's model matrix between `start_layer` and `end_layer` at `progress`.
#[must_use]
pub fn lerp_layer_matrix(
    start_layer: &SceneLayer,
    end_layer: &SceneLayer,
    width_px: u32,
    height_px: u32,
    progress: f32,
) -> Mat4 {
    let t = progress.clamp(0.0, 1.0);
    let a = layer_model_matrix_mat4(start_layer, width_px, height_px);
    let b = layer_model_matrix_mat4(end_layer, width_px, height_px);
    lerp_model_matrix_mat4(&a, &b, t)
}
