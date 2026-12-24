//! Stateless Photoshop blend-mode math shared by both raster backends.
//!
//! Mirrors `modules/compositor/src/taxonomy_compositor_blend_vo.py`. The
//! formula bodies are the single source of truth for the four non-normal
//! blend modes (multiply, screen, overlay, color_burn). The GPU rasterizer's
//! CPU-composite fallback calls these so its per-channel results stay
//! numerically identical.
//!
//! The home is taxonomy, not utility, for the same AES201 reason as the
//! other stateless GL helpers: a utility may not import a sibling utility,
//! so a shared stateless helper both backends call has no legal utility
//! home. The formula bodies (per-channel math) live here; the GPU/GL state
//! machinery (`glBlendFunc` factors, FBO readback, texture re-upload) stays
//! in the renderer utility.
//!
//! The four blend keys the compositor emits are exactly `multiply`, `screen`,
//! `overlay`, `color_burn`.

use image::{ImageBuffer, Rgba};

/// The four blend modes the compositor emits.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum BlendMode {
    Multiply,
    Screen,
    Overlay,
    ColorBurn,
}

impl BlendMode {
    /// Parse a blend-mode key. Returns `Err` for any string that is not one
    /// of the four supported modes.
    pub fn parse(key: &str) -> Result<Self, String> {
        match key {
            "multiply" => Ok(Self::Multiply),
            "screen" => Ok(Self::Screen),
            "overlay" => Ok(Self::Overlay),
            "color_burn" => Ok(Self::ColorBurn),
            _ => Err(format!(
                "Unknown blend mode {key:?}; expected one of: multiply, screen, overlay, color_burn"
            )),
        }
    }
}

fn channel_overlay(base: f32, ovl: f32) -> f32 {
    if base < 0.5 {
        2.0 * base * ovl
    } else {
        1.0 - 2.0 * (1.0 - base) * (1.0 - ovl)
    }
}

fn channel_color_burn(base: f32, ovl: f32, eps: f32) -> f32 {
    if ovl >= 1.0 - eps {
        base
    } else {
        let ratio = (1.0 - base) / (ovl + eps);
        (1.0 - ratio).clamp(0.0, 1.0)
    }
}

/// Blend `overlay_img` over `base_img` with a non-normal Photoshop mode.
///
/// Both images must be RGBA and the same size. Enforced at runtime; a size
/// mismatch returns `Err`.
///
/// Blend formulas (Photoshop standard, per channel, 0-1 range):
/// - multiply:    b * s
/// - screen:      1 - (1-b)*(1-s)
/// - overlay:     base<0.5 ? 2*b*s : 1-2*(1-b)*(1-s)
/// - color_burn:  1 - min(1, (1-b)/s), with eps guard on s=0
///
/// The result is the straight-alpha source-over composite. The W3C compositing
/// model for a non-normal blend where `base` may itself be partially
/// transparent is (per channel, all in 0-1 range):
///
/// ```text
///   t = 1 - src_a
///   out_a = base_a + src_a * (1 - base_a)
///
///   if out_a > 0:
///       base_rgb' = base_rgb / base_a          (un-premultiply;
///           undefined at base_a == 0 but multiplied by base_a in
///           the next step, so the product stays 0 — no NaN)
///       Bb = base_rgb' * t * base_a + s        (blend applied to
///           base's opaque color, weighted by base_a)
///       delta = Bb - s
///       out_rgb = s + base_a * delta           (== Bb, algebraically)
///   else:
///       out_rgb = 0
/// ```
///
/// When base is fully opaque (`base_a == 1`) this reduces exactly to the
/// simpler `out_rgb = base_rgb * (1 - src_a) + Bb * src_a`.
/// Rounding: Rust `f32` rounding uses round-to-even; the hardware `glBlendFunc`
/// path rounds via float→unorm conversion, so the two backends can differ by
/// up to 1 LSB at .5 boundaries — internal parity, not Photoshop parity.
pub fn blend_nonnormal(
    base_img: &ImageBuffer<Rgba<u8>, Vec<u8>>,
    overlay_img: &ImageBuffer<Rgba<u8>, Vec<u8>>,
    mode: &str,
) -> Result<ImageBuffer<Rgba<u8>, Vec<u8>>, String> {
    let mode = BlendMode::parse(mode)?;
    if base_img.dimensions() != overlay_img.dimensions() {
        return Err(format!(
            "base_img {:?} != overlay_img {:?}",
            base_img.dimensions(),
            overlay_img.dimensions()
        ));
    }

    let (width, height) = base_img.dimensions();
    let mut out = ImageBuffer::new(width, height);

    for y in 0..height {
        for x in 0..width {
            let base = base_img.get_pixel(x, y);
            let ovl = overlay_img.get_pixel(x, y);
            let base_a = base[3] as f32 / 255.0;
            let src_a = ovl[3] as f32 / 255.0;
            let base_rgb = [
                base[0] as f32 / 255.0,
                base[1] as f32 / 255.0,
                base[2] as f32 / 255.0,
            ];
            let ovl_rgb = [
                ovl[0] as f32 / 255.0,
                ovl[1] as f32 / 255.0,
                ovl[2] as f32 / 255.0,
            ];

            let blended_rgb: [f32; 3] = match mode {
                BlendMode::Multiply => [
                    base_rgb[0] * ovl_rgb[0],
                    base_rgb[1] * ovl_rgb[1],
                    base_rgb[2] * ovl_rgb[2],
                ],
                BlendMode::Screen => [
                    1.0 - (1.0 - base_rgb[0]) * (1.0 - ovl_rgb[0]),
                    1.0 - (1.0 - base_rgb[1]) * (1.0 - ovl_rgb[1]),
                    1.0 - (1.0 - base_rgb[2]) * (1.0 - ovl_rgb[2]),
                ],
                BlendMode::Overlay => [
                    channel_overlay(base_rgb[0], ovl_rgb[0]),
                    channel_overlay(base_rgb[1], ovl_rgb[1]),
                    channel_overlay(base_rgb[2], ovl_rgb[2]),
                ],
                BlendMode::ColorBurn => [
                    channel_color_burn(base_rgb[0], ovl_rgb[0], 1e-5),
                    channel_color_burn(base_rgb[1], ovl_rgb[1], 1e-5),
                    channel_color_burn(base_rgb[2], ovl_rgb[2], 1e-5),
                ],
            };

            // W3C compositing model for non-normal blends where base may be
            // partially transparent. Straight-alpha inputs; the result is
            // straight-alpha output.
            let t = 1.0 - src_a;
            let out_a = base_a + src_a * (1.0 - base_a);
            let out_rgb = if out_a > 0.0 {
                let delta = [
                    blended_rgb[0] - ovl_rgb[0],
                    blended_rgb[1] - ovl_rgb[1],
                    blended_rgb[2] - ovl_rgb[2],
                ];
                let blend_eff = [
                    ovl_rgb[0] + base_a * delta[0],
                    ovl_rgb[1] + base_a * delta[1],
                    ovl_rgb[2] + base_a * delta[2],
                ];
                let premul = [
                    base_a * t * base_rgb[0] + src_a * blend_eff[0],
                    base_a * t * base_rgb[1] + src_a * blend_eff[1],
                    base_a * t * base_rgb[2] + src_a * blend_eff[2],
                ];
                [
                    premul[0] / out_a.max(1e-8),
                    premul[1] / out_a.max(1e-8),
                    premul[2] / out_a.max(1e-8),
                ]
            } else {
                [0.0, 0.0, 0.0]
            };

            let out_a_u8 = (out_a * 255.0).round().clamp(0.0, 255.0) as u8;
            let out_r_u8 = (out_rgb[0] * 255.0).round().clamp(0.0, 255.0) as u8;
            let out_g_u8 = (out_rgb[1] * 255.0).round().clamp(0.0, 255.0) as u8;
            let out_b_u8 = (out_rgb[2] * 255.0).round().clamp(0.0, 255.0) as u8;

            out.put_pixel(x, y, Rgba([out_r_u8, out_g_u8, out_b_u8, out_a_u8]));
        }
    }

    Ok(out)
}
