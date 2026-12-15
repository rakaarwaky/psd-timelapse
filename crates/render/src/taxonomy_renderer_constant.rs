//! Domain constants for the Render feature.
//!
//! Mirrors `modules/renderer/src/taxonomy_renderer_constant.py`.
//! `PROGRESS_REPORT_INTERVAL` is re-exported from `psd_compositor` per §5 step 4.

pub use psd_compositor::taxonomy_compositor_constant::PROGRESS_REPORT_INTERVAL;

/// Maximum number of decoded layer textures held in the path pixel cache.
pub const RENDER_TEXTURE_CACHE_LIMIT: usize = 512;
/// Maximum number of GPU texture handles held in the GPU texture cache.
pub const GPU_TEXTURE_CACHE_LIMIT: usize = 64;
/// Maximum pixel count allowed for a single decoded texture (64 MP).
pub const MAX_TEXTURE_PIXELS: usize = 64 * 1024 * 1024;
/// Maximum entries in the perspective-coefficient memo.
pub const PERSPECTIVE_COEFF_CACHE_LIMIT: usize = 256;

/// Projected screen velocity threshold (px) below which 1 shutter sample is used.
pub const MOTION_BLUR_LOW_VELOCITY_PX: f32 = 0.75;
/// Projected screen velocity threshold (px) above which full shutter blur is used.
pub const MOTION_BLUR_HIGH_VELOCITY_PX: f32 = 4.0;
/// Per-segment velocity ratio above which a shutter window straddles a keyframe boundary.
pub const MOTION_BLUR_KEYFRAME_BOUNDARY_RATIO: f32 = 3.0;
/// Display gamma used for linear-light temporal supersampling.
pub const MOTION_BLUR_GAMMA: f32 = 2.2;
/// Row chunk height used during CPU linear-light accumulation.
pub const MOTION_BLUR_CHUNK_ROWS: usize = 128;

/// Seconds to wait when cancelling an external encoder process.
pub const CANCEL_WAIT_TIMEOUT_SECONDS: u64 = 5;
/// Default CRF quality factor when not overridden.
pub const FALLBACK_CRF: u8 = 18;
/// Default encoder preset name when not overridden.
pub const FALLBACK_PRESET: &str = "medium";
/// Default output pixel format for H.264.
pub const DEFAULT_PIXEL_FORMAT: &str = "yuv420p";
/// Default Linux DRM render node path for VAAPI fallback.
pub const VAAPI_DEVICE_PATH: &str = "/dev/dri/renderD128";
/// Default encoding timeout in seconds.
pub const DEFAULT_ENCODE_TIMEOUT_SECONDS: u64 = 300;
/// Minimum encoding timeout floor in seconds.
pub const MIN_ENCODE_TIMEOUT_SECONDS: u64 = 30;

/// Codecs that support MP4 `-movflags +faststart` in fallback FFmpeg mode.
pub const FASTSTART_CODECS: &[&str] = &[
    "libx264",
    "libopenh264",
    "mpeg4",
    "libx265",
    "h264_nvenc",
    "h264_vaapi",
    "hevc_vaapi",
];

/// Codecs that accept `-crf` / `-preset` in fallback FFmpeg mode.
pub const CRF_CAPABLE_CODECS: &[&str] = &["libx264", "libx265", "mpeg4"];

/// WGSL vertex shader for textured 2.5D quad rendering.
pub const WGSL_QUAD_VERTEX_SHADER: &str = r#"
struct Uniforms {
    mvp: mat4x4<f32>,
    opacity: f32,
};
@group(0) @binding(0) var<uniform> u: Uniforms;

struct VertexIn {
    @location(0) position: vec3<f32>,
    @location(1) uv: vec2<f32>,
};

struct VertexOut {
    @builtin(position) clip_pos: vec4<f32>,
    @location(0) uv: vec2<f32>,
};

@vertex
fn vs_main(in: VertexIn) -> VertexOut {
    var out: VertexOut;
    out.uv = vec2<f32>(in.uv.x, 1.0 - in.uv.y);
    out.clip_pos = u.mvp * vec4<f32>(in.position, 1.0);
    return out;
}
"#;

/// WGSL fragment shader for textured 2.5D quad rendering.
pub const WGSL_QUAD_FRAGMENT_SHADER: &str = r#"
@group(0) @binding(1) var source_tex: texture_2d<f32>;
@group(0) @binding(2) var source_sampler: sampler;

struct Uniforms {
    mvp: mat4x4<f32>,
    opacity: f32,
};
@group(0) @binding(0) var<uniform> u: Uniforms;

@fragment
fn fs_main(@location(0) uv: vec2<f32>) -> @location(0) vec4<f32> {
    let tex = textureSample(source_tex, source_sampler, uv);
    let alpha = tex.a * u.opacity;
    if (alpha <= 0.0) {
        discard;
    }
    return vec4<f32>(tex.rgb, alpha);
}
"#;

/// WGSL compute/fragment shader for linear-light shutter accumulation.
pub const WGSL_ACCUM_SHADER: &str = r#"
@group(0) @binding(0) var sample_tex: texture_2d<f32>;
@group(0) @binding(1) var sample_sampler: sampler;
struct AccumParams {
    weight: f32,
    gamma: f32,
};
@group(0) @binding(2) var<uniform> params: AccumParams;

@fragment
fn fs_accum(@location(0) uv: vec2<f32>) -> @location(0) vec4<f32> {
    let c = textureSample(sample_tex, sample_sampler, uv);
    let lin = pow(max(c.rgb, vec3<f32>(0.0)), vec3<f32>(params.gamma));
    return vec4<f32>(lin * params.weight, c.a * params.weight);
}
"#;

/// WGSL fragment shader for linear-to-sRGB gamma resolve.
pub const WGSL_RESOLVE_SHADER: &str = r#"
@group(0) @binding(0) var accum_tex: texture_2d<f32>;
@group(0) @binding(1) var accum_sampler: sampler;
struct ResolveParams {
    inv_gamma: f32,
};
@group(0) @binding(2) var<uniform> params: ResolveParams;

@fragment
fn fs_resolve(@location(0) uv: vec2<f32>) -> @location(0) vec4<f32> {
    let c = textureSample(accum_tex, accum_sampler, uv);
    let srgb = pow(clamp(c.rgb, vec3<f32>(0.0), vec3<f32>(1.0)), vec3<f32>(params.inv_gamma));
    return vec4<f32>(srgb, clamp(c.a, 0.0, 1.0));
}
"#;

/// WGSL compute shader for BT.709 limited-range RGBA -> I420 (YUV420p) conversion,
/// mirroring `effectcraft-gpu/src/shaders/yuv.wgsl`.
pub const WGSL_YUV420_COMPUTE_SHADER: &str = r#"
struct YuvParams {
    width: u32,
    height: u32,
    chroma_width: u32,
    plane_stride: u32,
};
@group(0) @binding(0) var<uniform> params: YuvParams;
@group(0) @binding(1) var input_tex: texture_2d<f32>;
@group(0) @binding(2) var<storage, read_write> out_planes: array<u32>;

@compute @workgroup_size(8, 8, 1)
fn cs_yuv420(@builtin(global_invocation_id) gid: vec3<u32>) {
    if (gid.x >= params.width || gid.y >= params.height) {
        return;
    }
    let px = textureLoad(input_tex, vec2<i32>(i32(gid.x), i32(gid.y)), 0);
    let luma = 0.2126 * px.r + 0.7152 * px.g + 0.0722 * px.b;
    let y_byte = u32(clamp(round(16.0 + 219.0 * luma), 16.0, 235.0));
    let idx = gid.y * params.width + gid.x;
    out_planes[idx >> 2u] = (out_planes[idx >> 2u] & ~(0xffu << ((idx & 3u) * 8u)))
        | (y_byte << ((idx & 3u) * 8u));
}
"#;
