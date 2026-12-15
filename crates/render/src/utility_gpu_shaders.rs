//! WGSL shader source bundles and descriptor helpers for the GPU rasterizer.
//!
//! Split from `utility_gpu_rasterizer.rs` to stay well under AES301's 1,000-line ceiling.
//! Imports `taxonomy_*` only (AES201 #5).

use crate::taxonomy_renderer_constant::{
    WGSL_ACCUM_SHADER, WGSL_QUAD_FRAGMENT_SHADER, WGSL_QUAD_VERTEX_SHADER, WGSL_RESOLVE_SHADER,
    WGSL_YUV420_COMPUTE_SHADER,
};
use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_gl_vo::ShaderProgramSpec;

/// Build the textured 2.5D quad shader specification.
#[must_use]
pub const fn quad_shader_spec() -> ShaderProgramSpec {
    ShaderProgramSpec {
        label: "psd_quad_2_5d",
        vertex_wgsl: WGSL_QUAD_VERTEX_SHADER,
        fragment_wgsl: WGSL_QUAD_FRAGMENT_SHADER,
        vertex_entry: "vs_main",
        fragment_entry: "fs_main",
    }
}

/// Build the linear-light shutter accumulation shader specification.
#[must_use]
pub const fn accum_shader_spec() -> ShaderProgramSpec {
    ShaderProgramSpec {
        label: "psd_shutter_accum",
        vertex_wgsl: WGSL_QUAD_VERTEX_SHADER,
        fragment_wgsl: WGSL_ACCUM_SHADER,
        vertex_entry: "vs_main",
        fragment_entry: "fs_accum",
    }
}

/// Build the linear-to-sRGB resolve shader specification.
#[must_use]
pub const fn resolve_shader_spec() -> ShaderProgramSpec {
    ShaderProgramSpec {
        label: "psd_shutter_resolve",
        vertex_wgsl: WGSL_QUAD_VERTEX_SHADER,
        fragment_wgsl: WGSL_RESOLVE_SHADER,
        vertex_entry: "vs_main",
        fragment_entry: "fs_resolve",
    }
}

/// Build the BT.709 I420 compute shader specification (mirrors `effectcraft-gpu`).
#[must_use]
pub const fn yuv420_shader_spec() -> ShaderProgramSpec {
    ShaderProgramSpec {
        label: "psd_yuv420_compute",
        vertex_wgsl: WGSL_QUAD_VERTEX_SHADER,
        fragment_wgsl: WGSL_YUV420_COMPUTE_SHADER,
        vertex_entry: "vs_main",
        fragment_entry: "cs_yuv420",
    }
}

/// Validate that a WGSL shader program spec contains non-empty entry points and sources.
///
/// # Errors
///
/// Returns `RendererError::GpuInitialization` if any source or entry point is empty.
pub fn validate_shader_spec(spec: &ShaderProgramSpec) -> Result<(), RendererError> {
    if spec.vertex_wgsl.trim().is_empty() || spec.fragment_wgsl.trim().is_empty() {
        return Err(RendererError::GpuInitialization(format!(
            "Shader '{}' has empty WGSL source",
            spec.label
        )));
    }
    if !spec.vertex_wgsl.contains(spec.vertex_entry) {
        return Err(RendererError::GpuInitialization(format!(
            "Shader '{}' missing vertex entry '{}'",
            spec.label, spec.vertex_entry
        )));
    }
    if !spec.fragment_wgsl.contains(spec.fragment_entry) {
        return Err(RendererError::GpuInitialization(format!(
            "Shader '{}' missing fragment entry '{}'",
            spec.label, spec.fragment_entry
        )));
    }
    Ok(())
}
