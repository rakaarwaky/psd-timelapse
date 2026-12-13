//! Offscreen render-target (FBO) specifications for GPU motion-blur accumulation.
//!
//! Mirrors `modules/renderer/src/taxonomy_renderer_fbo_vo.py`.

use serde::{Deserialize, Serialize};

/// Pixel format of an offscreen accumulation attachment.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub enum FboAttachmentFormat {
    /// 8-bit normalized sRGB/RGBA sample target.
    Rgba8Unorm,
    /// 32-bit floating-point linear-light accumulation target.
    Rgba32Float,
}

/// Specification of one offscreen render target.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct FboSpecVO {
    /// Width in pixels.
    pub width: usize,
    /// Height in pixels.
    pub height: usize,
    /// Color attachment format.
    pub format: FboAttachmentFormat,
}

/// Ping-pong accumulation FBO pair + sample FBO specification.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
pub struct FboPairVO {
    /// Sample target (uint8 RGBA).
    pub sample_fbo: FboSpecVO,
    /// Ping-pong accumulator A (float32 linear light).
    pub accum_a: FboSpecVO,
    /// Ping-pong accumulator B (float32 linear light).
    pub accum_b: FboSpecVO,
}

/// Create the FBO specifications for a given output `(width, height)`.
#[must_use]
pub const fn create_accum_fbo_spec(width: usize, height: usize) -> FboPairVO {
    let sample_fbo = FboSpecVO {
        width,
        height,
        format: FboAttachmentFormat::Rgba8Unorm,
    };
    let accum = FboSpecVO {
        width,
        height,
        format: FboAttachmentFormat::Rgba32Float,
    };
    FboPairVO {
        sample_fbo,
        accum_a: accum,
        accum_b: accum,
    }
}
