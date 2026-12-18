//! WGSL shader stage descriptor for the GPU rasterizer.
//!
//! Mirrors `modules/renderer/src/taxonomy_renderer_gl_vo.py`.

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
