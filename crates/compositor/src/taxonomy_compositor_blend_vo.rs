//! Stateless Photoshop blend-mode math shared by both raster backends.
//!
//! Mirrors `modules/compositor/src/taxonomy_compositor_blend_vo.py`. The formula
//! bodies are the single source of truth for the four non-normal blend modes
//! (multiply, screen, overlay, color_burn). Both the CPU software rasterizer
//! (`utility_software_rasterizer`) and the GPU rasterizer's CPU-composite
//! fallback call this so their per-channel results stay numerically identical.
//!
//! The home is taxonomy, not utility, for the same AES201 reason as the other
//! stateless GL helpers: a utility may not import a sibling utility, so a
//! shared stateless helper both backends call has no legal utility home. The
//! formula bodies (per-channel math) live here; the GPU/GL state machinery
//! (`glBlendFunc` factors, FBO readback, texture re-upload) stays in the
//! renderer utility.
//!
//! The four blend keys the compositor emits are exactly `multiply`, `screen`,
//! `overlay`, `color_burn`. Any other string raises `ValueError`.

use image::{ImageBuffer, Rgba};

/// Primary marker type grouping the compositor blend-mode helpers.
#[derive(Debug, Default, Clone, Copy)]
pub struct CompositorBlender;

/// The four blend keys the compositor emits. Any other string raises
/// `ValueError` at dispatch — a typo like "Overlay" or "colour_burn" would
/// silently produce color_burn with a fallback branch, which defeats the
/// single-source-of-truth goal of this module.
const VALID_MODES: &[&str] = &["multiply", "screen", "overlay", "color_burn"];

/// Blend `overlay_img` over `base_img` with a non-normal Photoshop mode.
///
/// Both images must be RGBA and the same size. Enforced at runtime; a size
/// mismatch raises `ValueError`.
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
/// The `Bb` formulation is used here because it is numerically stable at the
/// `base_a == 0` boundary: `base_rgb' * base_a` collapses to
/// `base_rgb / base_a * base_a → base_rgb * 0 = 0` with no NaN or inf, so no
/// special-casing of the transparent-base corner is needed. The algebraically
/// identical `s + base_a*(Bb - s)` form is the one in the W3C spec; this is
/// the same expression with `Bb` expanded.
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
    if base_img.dimensions() != overlay_img.dimensions() {
        return Err(format!(
            "base_img {:?} != overlay_img {:?}",
            base_img.dimensions(),
            overlay_img.dimensions()
        ));
    }
    if !VALID_MODES.contains(&mode) {
        return Err(format!(
            "Unknown blend mode {mode:?}; expected one of: {:?}",
            VALID_MODES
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

            let blended_rgb = match mode {
                "multiply" => [
                    base_rgb[0] * ovl_rgb[0],
                    base_rgb[1] * ovl_rgb[1],
                    base_rgb[2] * ovl_rgb[2],
                ],
                "screen" => [
                    1.0 - (1.0 - base_rgb[0]) * (1.0 - ovl_rgb[0]),
                    1.0 - (1.0 - base_rgb[1]) * (1.0 - ovl_rgb[1]),
                    1.0 - (1.0 - base_rgb[2]) * (1.0 - ovl_rgb[2]),
                ],
                "overlay" => [
                    if base_rgb[0] < 0.5 {
                        2.0 * base_rgb[0] * ovl_rgb[0]
                    } else {
                        1.0 - 2.0 * (1.0 - base_rgb[0]) * (1.0 - ovl_rgb[0])
                    },
                    if base_rgb[1] < 0.5 {
                        2.0 * base_rgb[1] * ovl_rgb[1]
                    } else {
                        1.0 - 2.0 * (1.0 - base_rgb[1]) * (1.0 - ovl_rgb[1])
                    },
                    if base_rgb[2] < 0.5 {
                        2.0 * base_rgb[2] * ovl_rgb[2]
                    } else {
                        1.0 - 2.0 * (1.0 - base_rgb[2]) * (1.0 - ovl_rgb[2])
                    },
                ],
                "color_burn" => {
                    let eps = 1e-5;
                    [
                        if ovl_rgb[0] >= 1.0 - eps {
                            base_rgb[0]
                        } else {
                            let ratio: f32 = (1.0 - base_rgb[0]) / (ovl_rgb[0] + eps);
                            let safe_ratio = if ratio.is_nan() { 0.0 } else { ratio };
                            (1.0 - safe_ratio).clamp(0.0, 1.0)
                        },
                        if ovl_rgb[1] >= 1.0 - eps {
                            base_rgb[1]
                        } else {
                            let ratio: f32 = (1.0 - base_rgb[1]) / (ovl_rgb[1] + eps);
                            let safe_ratio = if ratio.is_nan() { 0.0 } else { ratio };
                            (1.0 - safe_ratio).clamp(0.0, 1.0)
                        },
                        if ovl_rgb[2] >= 1.0 - eps {
                            base_rgb[2]
                        } else {
                            let ratio: f32 = (1.0 - base_rgb[2]) / (ovl_rgb[2] + eps);
                            let safe_ratio = if ratio.is_nan() { 0.0 } else { ratio };
                            (1.0 - safe_ratio).clamp(0.0, 1.0)
                        },
                    ]
                }
                _ => return Err(format!("Unknown blend mode {mode:?}")),
            };

            // W3C compositing model for non-normal blends where base may be
            // partially transparent. Straight-alpha inputs; the result is
            // straight-alpha output.
            //
            //   t = 1 - src_a
            //   out_a = base_a + src_a * (1 - base_a)
            //   delta = blended - ovl_rgb
            //   blend_eff = ovl_rgb + base_a * delta
            //   premul = base_a * t * base_rgb + src_a * blend_eff
            //   out_rgb = premul / out_a   (0 when out_a == 0)
            //
            // When base_a == 1 (opaque base):
            //   out_a = 1 + src_a*(0) = 1
            //   delta = blended - ovl_rgb
            //   blend_eff = ovl_rgb + 1*(blended - ovl_rgb) = blended
            //   premul = 1*t*base_rgb + src_a*blended = base_rgb*(1-src_a) + src_a*blended
            //   out_rgb = premul / 1 = base_rgb*(1-src_a) + src_a*blended  ✓
            //
            // When base_a == 0 (fully transparent base):
            //   out_a = 0 + src_a = src_a
            //   delta = blended - ovl_rgb
            //   blend_eff = ovl_rgb + 0*(...) = ovl_rgb
            //   premul = 0*t*base_rgb + src_a*ovl_rgb = src_a*ovl_rgb
            //   out_rgb = src_a*ovl_rgb / src_a = ovl_rgb  ✓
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

#[cfg(test)]
mod tests {
    use super::*;
    use image::{ImageBuffer, Rgba};

    fn solid(r: u8, g: u8, b: u8, a: u8) -> ImageBuffer<Rgba<u8>, Vec<u8>> {
        ImageBuffer::from_fn(2, 2, |_, _| Rgba([r, g, b, a]))
    }

    #[test]
    fn multiply_black_over_white_yields_black() {
        let base = solid(255, 255, 255, 255);
        let overlay = solid(0, 0, 0, 255);
        let out = blend_nonnormal(&base, &overlay, "multiply").unwrap();
        assert_eq!(out.get_pixel(0, 0), &Rgba([0, 0, 0, 255]));
    }

    #[test]
    fn screen_white_over_black_yields_white() {
        let base = solid(0, 0, 0, 255);
        let overlay = solid(255, 255, 255, 255);
        let out = blend_nonnormal(&base, &overlay, "screen").unwrap();
        assert_eq!(out.get_pixel(0, 0), &Rgba([255, 255, 255, 255]));
    }

    #[test]
    fn overlay_mid_gray_preserves_mid_gray() {
        let base = solid(128, 128, 128, 255);
        let overlay = solid(128, 128, 128, 255);
        let out = blend_nonnormal(&base, &overlay, "overlay").unwrap();
        assert_eq!(out.get_pixel(0, 0), &Rgba([128, 128, 128, 255]));
    }

    #[test]
    fn color_burn_black_over_white_preserves_white_and_mid_gray_yields_black() {
        let white_base = solid(255, 255, 255, 255);
        let overlay = solid(0, 0, 0, 255);
        let white_out = blend_nonnormal(&white_base, &overlay, "color_burn").unwrap();
        assert_eq!(white_out.get_pixel(0, 0), &Rgba([255, 255, 255, 255]));

        let gray_base = solid(128, 128, 128, 255);
        let gray_out = blend_nonnormal(&gray_base, &overlay, "color_burn").unwrap();
        assert_eq!(gray_out.get_pixel(0, 0), &Rgba([0, 0, 0, 255]));
    }

    #[test]
    fn unknown_mode_returns_error() {
        let base = solid(128, 128, 128, 255);
        let overlay = solid(128, 128, 128, 255);
        assert!(blend_nonnormal(&base, &overlay, "unknown").is_err());
    }

    #[test]
    fn size_mismatch_returns_error() {
        let base = ImageBuffer::from_fn(2, 2, |_, _| Rgba([128, 128, 128, 255]));
        let overlay = ImageBuffer::from_fn(3, 3, |_, _| Rgba([128, 128, 128, 255]));
        assert!(blend_nonnormal(&base, &overlay, "multiply").is_err());
    }
}
