//! Motion-blur accumulation state and linear-light resolve helpers.
//!
//! Mirrors `modules/renderer/src/taxonomy_renderer_fbo_accum_vo.py`.

use crate::taxonomy_renderer_constant::MOTION_BLUR_GAMMA;
use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_fbo_vo::{FboPairVO, create_accum_fbo_spec};

/// State descriptor for the ping-pong linear-light accumulation pass.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct FboAccumStateVO {
    /// Configured FBO specs.
    pub fbo_pair: FboPairVO,
    /// Index of the current ping-pong target (`0` or `1`).
    pub active_index: usize,
    /// Whether the accumulation pass is initialized.
    pub active: bool,
}

impl FboAccumStateVO {
    /// Create a new accumulation state for `(width, height)`.
    #[must_use]
    pub const fn new(width: usize, height: usize) -> Self {
        Self {
            fbo_pair: create_accum_fbo_spec(width, height),
            active_index: 0,
            active: true,
        }
    }

    /// Toggle the ping-pong target index.
    pub fn flip(&mut self) {
        self.active_index = 1 - self.active_index;
    }
}

/// Accumulate RGBA8 shutter samples in linear light (`gamma = 2.2`) and resolve to sRGB uint8.
///
/// # Errors
///
/// Returns `RendererError::Rasterization` when sample/weight counts or byte lengths mismatch.
pub fn accumulate_rgba_linear_light(
    samples: &[&[u8]],
    weights: &[f32],
    width: usize,
    height: usize,
) -> Result<Vec<u8>, RendererError> {
    if samples.is_empty() || samples.len() != weights.len() {
        return Err(RendererError::Rasterization(
            "motion blur requires matching non-empty samples and weights".to_owned(),
        ));
    }
    let expected = width.saturating_mul(height).saturating_mul(4);
    if samples.iter().any(|s| s.len() != expected) {
        return Err(RendererError::Rasterization(format!(
            "motion-blur sample must contain {expected} RGBA bytes"
        )));
    }
    let total_weight: f32 = weights.iter().copied().sum();
    if total_weight <= 0.0 || !total_weight.is_finite() {
        return Err(RendererError::Rasterization(
            "motion-blur weights must have a positive finite sum".to_owned(),
        ));
    }
    if samples.len() == 1 {
        return Ok(samples[0].to_vec());
    }

    let mut lut = [0.0f32; 256];
    for (i, slot) in lut.iter_mut().enumerate() {
        *slot = (i as f32 / 255.0).powf(MOTION_BLUR_GAMMA);
    }

    let norm_weights: Vec<f32> = weights.iter().map(|w| w / total_weight).collect();
    let inv_gamma = 1.0 / MOTION_BLUR_GAMMA;
    let mut output = vec![0u8; expected];

    for px in 0..(width * height) {
        let base = px * 4;
        let mut r_lin = 0.0f32;
        let mut g_lin = 0.0f32;
        let mut b_lin = 0.0f32;
        let mut a_acc = 0.0f32;
        for (sample, &w) in samples.iter().zip(&norm_weights) {
            r_lin += lut[usize::from(sample[base])] * w;
            g_lin += lut[usize::from(sample[base + 1])] * w;
            b_lin += lut[usize::from(sample[base + 2])] * w;
            a_acc += f32::from(sample[base + 3]) * w;
        }
        output[base] = (r_lin.max(0.0).powf(inv_gamma) * 255.0)
            .round()
            .clamp(0.0, 255.0) as u8;
        output[base + 1] = (g_lin.max(0.0).powf(inv_gamma) * 255.0)
            .round()
            .clamp(0.0, 255.0) as u8;
        output[base + 2] = (b_lin.max(0.0).powf(inv_gamma) * 255.0)
            .round()
            .clamp(0.0, 255.0) as u8;
        output[base + 3] = a_acc.round().clamp(0.0, 255.0) as u8;
    }

    Ok(output)
}
