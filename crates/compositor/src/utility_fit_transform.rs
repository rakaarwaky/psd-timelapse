//! Standalone utility: PSD canvas → EffectCraft composition fit transform.
//!
//! Pure computation with no dependencies on other utilities — only the
//! standard `f64` arithmetic used by the compositor to scale a PSD canvas into
//! the target 1080×1920 composition and center it.

/// Compute uniform scale and center offset to fit a PSD canvas `(psd_w, psd_h)`
/// inside the target EffectCraft composition `(comp_w, comp_h)`.
///
/// Returns `(fit_scale, offset_x, offset_y)`. When any dimension is non-finite
/// or `<= 0.0`, returns `(1.0, 0.0, 0.0)`.
#[must_use]
pub fn compute_psd_fit_transform(
    psd_w: f64,
    psd_h: f64,
    comp_w: f64,
    comp_h: f64,
) -> (f64, f64, f64) {
    if !psd_w.is_finite()
        || !psd_h.is_finite()
        || !comp_w.is_finite()
        || !comp_h.is_finite()
        || psd_w <= 0.0
        || psd_h <= 0.0
        || comp_w <= 0.0
        || comp_h <= 0.0
    {
        return (1.0, 0.0, 0.0);
    }
    let scale = (comp_w / psd_w).min(comp_h / psd_h);
    let offset_x = (comp_w - psd_w * scale) * 0.5;
    let offset_y = (comp_h - psd_h * scale) * 0.5;
    (scale, offset_x, offset_y)
}
