//! Canvas fit and imported-layer naming helpers.
//!
//! Stateless transforms that map PSD canvas geometry into the EffectCraft
//! composition frame, and canonicalize imported layer names/ids.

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

/// Strip a trailing `/<file>.psd` or `\<file>.psd` (or `.psb`) suffix from an
/// imported EffectCraft layer name while preserving legitimate `/` in layer
/// names like `"BG / Sky"`.
#[must_use]
pub fn clean_imported_layer_name(name: &str) -> String {
    let trimmed = name.trim();
    if let Some((prefix, suffix)) = trimmed.rsplit_once(['/', '\\']) {
        let lower = suffix.trim().to_ascii_lowercase();
        if lower.ends_with(".psd") || lower.ends_with(".psb") {
            let cleaned = prefix.trim();
            if !cleaned.is_empty() {
                return cleaned.to_owned();
            }
        }
    }
    trimmed.to_owned()
}

/// Convert a PSD layer name to the manifest's canonical layer id.
pub fn layer_manifest_key(name: &str) -> String {
    let base = clean_imported_layer_name(name);
    let Some(num) = base
        .rsplit_once(' ')
        .and_then(|(_, rest)| rest.parse::<usize>().ok())
    else {
        return String::new();
    };
    format!("layer_{num}")
}
