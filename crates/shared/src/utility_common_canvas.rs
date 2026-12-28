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

#[cfg(test)]
mod tests {
    use super::fit_canvas;

    #[test]
    fn equal_canvases_yield_identity() {
        assert_eq!(
            fit_canvas((1080.0, 1920.0), (1080.0, 1920.0)),
            (1.0, 0.0, 0.0)
        );
    }

    #[test]
    fn non_positive_input_falls_back_to_identity() {
        assert_eq!(fit_canvas((0.0, 1920.0), (1080.0, 1920.0)), (1.0, 0.0, 0.0));
        assert_eq!(
            fit_canvas((1080.0, 1920.0), (-1.0, 1920.0)),
            (1.0, 0.0, 0.0)
        );
    }

    #[test]
    fn scale_is_min_ratio_and_offsets_center_the_source() {
        assert_eq!(
            fit_canvas((540.0, 960.0), (1080.0, 1920.0)),
            (2.0, 0.0, 0.0)
        );
        let (scale, dx, dy) = fit_canvas((2160.0, 960.0), (1080.0, 1920.0));
        assert_eq!(scale, 1080.0 / 2160.0);
        assert_eq!(dx, 0.0);
        assert_eq!(dy, (1920.0 - 960.0 * scale) * 0.5);
    }
}
