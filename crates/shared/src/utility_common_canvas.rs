//! Geometry shared by PSD-space motion and composition layout.

/// Uniform scale and centered offsets that fit a source canvas into an output canvas.
#[must_use]
pub fn fit_canvas(source: (f64, f64), output: (f64, f64)) -> (f64, f64, f64) {
    let (source_w, source_h) = source;
    let (output_w, output_h) = output;
    if [source_w, source_h, output_w, output_h]
        .iter()
        .any(|&size| !size.is_finite() || size <= 0.0)
    {
        return (1.0, 0.0, 0.0);
    }
    let scale = (output_w / source_w).min(output_h / source_h);
    (
        scale,
        (output_w - source_w * scale) * 0.5,
        (output_h - source_h * scale) * 0.5,
    )
}
