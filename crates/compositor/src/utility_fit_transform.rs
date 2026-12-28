//! Standalone utility: PSD canvas → EffectCraft composition fit transform.
//!
//! Compatibility adapter for the shared fit used by animation and compositing.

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
    psd_shared::utility_common_canvas::fit_canvas((psd_w, psd_h), (comp_w, comp_h))
}
