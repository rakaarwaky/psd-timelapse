//! Pure float geometry for the Photoshop chrome frame (safe zones, viewport math).
//!
//! The `utility_photoshop_geometry.py` file does not exist in the Python
//! compositor (removed in #589/#578); this keeps the Photoshop workspace
//! geometry that `capabilities_design_mockup.py` computed inline in one
//! stateless home, mirroring the plan inventory's `utility_photoshop_geometry`
//! entry. No pixels here — rectangles and clamps only.

use crate::taxonomy_design_mockup_vo::FloatRect;

/// Return the union of two rectangles.
#[must_use]
pub fn rect_union(a: FloatRect, b: FloatRect) -> FloatRect {
    (a.0.min(b.0), a.1.min(b.1), a.2.max(b.2), a.3.max(b.3))
}

/// Return the intersection of two rectangles, or a degenerate rect when empty.
#[must_use]
pub fn rect_intersection(a: FloatRect, b: FloatRect) -> FloatRect {
    let left = a.0.max(b.0);
    let top = a.1.max(b.1);
    let right = a.2.min(b.2);
    let bottom = a.3.min(b.3);
    (left, top, right.max(left), bottom.max(top))
}

/// Clamp `rect` to stay inside `bounds`.
#[must_use]
pub fn clamp_rect_inside(rect: FloatRect, bounds: FloatRect) -> FloatRect {
    let width = rect.2 - rect.0;
    let height = rect.3 - rect.1;
    let left = rect.0.clamp(bounds.0, (bounds.2 - width).max(bounds.0));
    let top = rect.1.clamp(bounds.1, (bounds.3 - height).max(bounds.1));
    (left, top, left + width, top + height)
}

/// Shrink `rect` by `inset` on every side (degenerates to a point when oversized).
#[must_use]
pub fn inset_rect(rect: FloatRect, inset: f32) -> FloatRect {
    let left = (rect.0 + inset).min(rect.2);
    let top = (rect.1 + inset).min(rect.3);
    let right = (rect.2 - inset).max(left);
    let bottom = (rect.3 - inset).max(top);
    (left, top, right, bottom)
}

/// Width of a rectangle (`right - left`, floored at zero).
#[must_use]
pub fn rect_width(rect: FloatRect) -> f32 {
    (rect.2 - rect.0).max(0.0)
}

/// Height of a rectangle (`bottom - top`, floored at zero).
#[must_use]
pub fn rect_height(rect: FloatRect) -> f32 {
    (rect.3 - rect.1).max(0.0)
}

/// Centre of a rectangle.
#[must_use]
pub fn rect_center(rect: FloatRect) -> (f32, f32) {
    ((rect.0 + rect.2) / 2.0, (rect.1 + rect.3) / 2.0)
}

/// Inset `rect` toward its own centre by `fraction` of its size on each axis.
#[must_use]
pub fn centered_shrink(rect: FloatRect, fraction: f32) -> FloatRect {
    let f = fraction.clamp(0.0, 1.0);
    let inset_x = rect_width(rect) * f / 2.0;
    let inset_y = rect_height(rect) * f / 2.0;
    inset_rect(rect, inset_x.min(inset_y))
}

/// Return the positioned export rectangle the scene assembly derives from the
/// document viewport and the shared fit factor (mirrors the Python
/// `document_export_rect` arithmetic): shrink the viewport to the document,
/// keep the document's centre.
#[must_use]
pub fn document_export_rect(
    document_viewport: FloatRect,
    document_rect: FloatRect,
    fit_factor: f32,
) -> FloatRect {
    let (cx, cy) = rect_center(document_rect);
    let w = rect_width(document_rect) * fit_factor;
    let h = rect_height(document_rect) * fit_factor;
    let mut rect = (cx - w / 2.0, cy - h / 2.0, cx + w / 2.0, cy + h / 2.0);
    rect = rect_intersection(rect, document_viewport);
    rect_intersection(rect, document_viewport)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn rect_union_takes_outer_edges() {
        assert_eq!(
            rect_union((0.0, 0.0, 10.0, 10.0), (5.0, 5.0, 20.0, 20.0)),
            (0.0, 0.0, 20.0, 20.0)
        );
    }

    #[test]
    fn rect_intersection_clamps_to_overlap() {
        assert_eq!(
            rect_intersection((0.0, 0.0, 10.0, 10.0), (5.0, 5.0, 20.0, 20.0)),
            (5.0, 5.0, 10.0, 10.0)
        );
    }

    #[test]
    fn inset_rect_degenerates_safely() {
        let r = inset_rect((0.0, 0.0, 10.0, 10.0), 100.0);
        assert!(r.2 >= r.0 && r.3 >= r.1);
    }

    #[test]
    fn document_export_rect_stays_inside_viewport() {
        let r = document_export_rect((0.0, 0.0, 100.0, 100.0), (10.0, 10.0, 90.0, 90.0), 1.5);
        assert!(r.0 >= 0.0 && r.2 <= 100.0 && r.1 >= 0.0 && r.3 <= 100.0);
    }
}
