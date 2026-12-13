//! Stateless quad geometry and MVP uniform helpers for the GPU rasterizer.
//!
//! Mirrors `modules/renderer/src/taxonomy_renderer_gl_vo.py`.

use psd_compositor::taxonomy_compositor_scene_vo::{CameraState, SceneLayer};
use serde::{Deserialize, Serialize};

use crate::taxonomy_renderer_vo::{
    Mat4, layer_model_matrix_mat4, look_at_mat4, mat4_mul, perspective_mat4,
};

/// Single vertex of a textured 2.5D unit quad.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct QuadVertexVO {
    /// Local 3D position `(x, y, z)`.
    pub position: [f32; 3],
    /// Texture UV coordinates `(u, v)`.
    pub uv: [f32; 2],
}

/// Unit quad vertices (`[-0.5, 0.5]` in X/Y, `z = 0`).
pub const QUAD_VERTICES: [QuadVertexVO; 4] = [
    QuadVertexVO {
        position: [-0.5, -0.5, 0.0],
        uv: [0.0, 0.0],
    },
    QuadVertexVO {
        position: [0.5, -0.5, 0.0],
        uv: [1.0, 0.0],
    },
    QuadVertexVO {
        position: [0.5, 0.5, 0.0],
        uv: [1.0, 1.0],
    },
    QuadVertexVO {
        position: [-0.5, 0.5, 0.0],
        uv: [0.0, 1.0],
    },
];

/// Triangle indices for [`QUAD_VERTICES`].
pub const QUAD_INDICES: [u32; 6] = [0, 1, 2, 2, 3, 0];

/// Uniform block uploaded per drawn layer.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct UniformBlockVO {
    /// Combined `projection * view * model` matrix.
    pub mvp: Mat4,
    /// Layer opacity `[0.0, 1.0]`.
    pub opacity: f32,
}

/// Validated WGSL shader stage pair for a render pass.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ShaderProgramSpec {
    /// Human-readable pass label.
    pub label: &'static str,
    /// WGSL vertex shader source.
    pub vertex_wgsl: &'static str,
    /// WGSL fragment shader source.
    pub fragment_wgsl: &'static str,
    /// Vertex entry-point symbol.
    pub vertex_entry: &'static str,
    /// Fragment entry-point symbol.
    pub fragment_entry: &'static str,
}

/// Compute the combined `projection * view * model` matrix for a layer.
#[must_use]
pub fn mvp_matrix_for_layer(
    layer: &SceneLayer,
    width_px: u32,
    height_px: u32,
    camera: &CameraState,
    output_size: (usize, usize),
) -> Mat4 {
    let model = layer_model_matrix_mat4(layer, width_px, height_px);
    let view = look_at_mat4(camera);
    let proj = perspective_mat4(camera, output_size);
    let pv = mat4_mul(&proj, &view);
    mat4_mul(&pv, &model)
}
