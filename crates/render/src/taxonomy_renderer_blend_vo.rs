//! Per-layer blend-mode state and targeted composite helpers for Render.
//!
//! Mirrors `modules/renderer/src/taxonomy_renderer_blend_vo.py`.

use psd_compositor::taxonomy_compositor_blend_vo::blend_nonnormal;
use psd_shared::taxonomy_common_vo::BlendMode;

/// Hardware blend factor pair for wgpu/GL-compatible blend modes.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum BlendDispatchMode {
    /// Standard Porter-Duff source-over (`normal`).
    Normal,
    /// Hardware-approximated blend mode (`multiply`, `screen`).
    HardwareFactors,
    /// Non-separable / shader-or-CPU composite (`overlay`, `color_burn`, `color_dodge`, etc.).
    NonNormalComposite,
}

/// Classify how a `BlendMode` should be dispatched by the rasterizer.
#[must_use]
pub fn blend_dispatch_mode(mode: BlendMode) -> BlendDispatchMode {
    match mode {
        BlendMode::Normal => BlendDispatchMode::Normal,
        BlendMode::Multiply | BlendMode::Screen => BlendDispatchMode::HardwareFactors,
        _ => BlendDispatchMode::NonNormalComposite,
    }
}

/// Parse a Photoshop blend-mode key string into a `BlendMode` (defaults to `Normal`).
#[must_use]
pub fn parse_blend_mode(key: &str) -> BlendMode {
    match key.trim().to_ascii_lowercase().as_str() {
        "multiply" => BlendMode::Multiply,
        "screen" => BlendMode::Screen,
        "overlay" => BlendMode::Overlay,
        "darken" => BlendMode::Darken,
        "lighten" => BlendMode::Lighten,
        "color_dodge" | "color dodge" => BlendMode::ColorDodge,
        "color_burn" | "color burn" => BlendMode::ColorBurn,
        "hard_light" | "hard light" => BlendMode::HardLight,
        "soft_light" | "soft light" => BlendMode::SoftLight,
        "difference" => BlendMode::Difference,
        "exclusion" => BlendMode::Exclusion,
        "hue" => BlendMode::Hue,
        "saturation" => BlendMode::Saturation,
        "color" => BlendMode::Color,
        "luminosity" => BlendMode::Luminosity,
        _ => BlendMode::Normal,
    }
}

/// Composite a pre-warped `RgbaImage` layer onto `canvas` using `mode_key`.
pub fn composite_layer_rgba(
    canvas: &mut image::RgbaImage,
    warped: &image::RgbaImage,
    mode_key: &str,
) {
    let mode = parse_blend_mode(mode_key);
    let width = canvas.width().min(warped.width());
    let height = canvas.height().min(warped.height());
    if mode == BlendMode::Normal {
        for y in 0..height {
            for x in 0..width {
                let dst = canvas.get_pixel_mut(x, y);
                let src = warped.get_pixel(x, y);
                let sa = f32::from(src[3]) / 255.0;
                if sa <= 0.0 {
                    continue;
                }
                let da = f32::from(dst[3]) / 255.0;
                let out_a = sa + da * (1.0 - sa);
                if out_a <= 0.0 {
                    *dst = image::Rgba([0, 0, 0, 0]);
                    continue;
                }
                for c in 0..3 {
                    let sc = f32::from(src[c]) / 255.0;
                    let dc = f32::from(dst[c]) / 255.0;
                    let out_c = (sc * sa + dc * da * (1.0 - sa)) / out_a;
                    dst[c] = (out_c * 255.0).round().clamp(0.0, 255.0) as u8;
                }
                dst[3] = (out_a * 255.0).round().clamp(0.0, 255.0) as u8;
            }
        }
        return;
    }

    // For non-normal modes, crop/copy to matching dimensions and delegate to compositor's blend_nonnormal.
    if canvas.dimensions() == warped.dimensions() {
        if let Ok(blended) = blend_nonnormal(canvas, warped, mode_key) {
            *canvas = blended;
        }
    } else {
        let mut aligned = image::RgbaImage::new(canvas.width(), canvas.height());
        for y in 0..height {
            for x in 0..width {
                aligned.put_pixel(x, y, *warped.get_pixel(x, y));
            }
        }
        if let Ok(blended) = blend_nonnormal(canvas, &aligned, mode_key) {
            *canvas = blended;
        }
    }
}
