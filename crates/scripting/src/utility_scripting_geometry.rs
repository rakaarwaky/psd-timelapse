//! Stateless geometry utility functions for PSD layer processing.
//!
//! Note: retained in-crate per the documented AES404 deviation in `BACKLOG.md`.
//! Imports taxonomy only (AES201 #5).

use crate::taxonomy_scripting_constant::MAX_LAYER_RASTER_PIXELS;

/// Strip export artifacts: ASCII control characters (`0x00..=0x1F`, `0x7F`) and edge whitespace.
///
/// Preserves meaningful content (case, unicode, inner spaces); removes only
/// non-printable padding such as trailing null bytes emitted by PSD tools.
#[must_use]
pub fn sanitize_name(raw: &str) -> String {
    raw.chars()
        .filter(|&ch| {
            let code = ch as u32;
            !(code <= 0x1f || code == 0x7f)
        })
        .collect::<String>()
        .trim()
        .to_owned()
}

/// Convert a PSD bounding box `(left, top, right, bottom)` into `(left, top, width, height)`.
#[must_use]
pub fn extract_bbox(bbox: Option<(i32, i32, i32, i32)>) -> (i32, i32, i32, i32) {
    let Some((left, top, right, bottom)) = bbox else {
        return (0, 0, 0, 0);
    };
    let width = right.saturating_sub(left).max(0);
    let height = bottom.saturating_sub(top).max(0);
    (left, top, width, height)
}

/// Return `true` when a layer bounding box exceeds `MAX_LAYER_RASTER_PIXELS`.
#[must_use]
pub fn exceeds_raster_budget(width: i64, height: i64) -> bool {
    if width <= 0 || height <= 0 {
        return false;
    }
    width.saturating_mul(height) > MAX_LAYER_RASTER_PIXELS
}

/// Return the non-transparent content bounds `(left, top, width, height)` in document coordinates.
#[must_use]
pub fn tight_content_bbox_from_alpha(
    base_left: i32,
    base_top: i32,
    width: usize,
    height: usize,
    alpha: &[u8],
) -> (i32, i32, i32, i32) {
    if width == 0 || height == 0 || alpha.len() < width.saturating_mul(height) {
        return (0, 0, 0, 0);
    }

    let mut min_row = usize::MAX;
    let mut max_row = 0usize;
    let mut min_col = usize::MAX;
    let mut max_col = 0usize;
    let mut found = false;

    for row in 0..height {
        let row_offset = row * width;
        let row_slice = &alpha[row_offset..row_offset + width];
        for (col, &value) in row_slice.iter().enumerate() {
            if value > 0 {
                found = true;
                if row < min_row {
                    min_row = row;
                }
                if row > max_row {
                    max_row = row;
                }
                if col < min_col {
                    min_col = col;
                }
                if col > max_col {
                    max_col = col;
                }
            }
        }
    }

    if !found {
        return (0, 0, 0, 0);
    }

    let left = base_left.saturating_add(min_col as i32);
    let top = base_top.saturating_add(min_row as i32);
    let content_width = (max_col - min_col + 1) as i32;
    let content_height = (max_row - min_row + 1) as i32;
    (left, top, content_width, content_height)
}

/// Return `(major_extent, minor_extent, angle_degrees)` for inked pixels (`alpha > 0`).
///
/// Mirrors `numpy.cov` + `numpy.linalg.eigh` on 2D `(x, y)` coordinates using
/// closed-form 2x2 symmetric eigendecomposition.
#[must_use]
pub fn oriented_extent_from_alpha(width: usize, height: usize, alpha: &[u8]) -> (f64, f64, f64) {
    if width == 0 || height == 0 || alpha.len() < width.saturating_mul(height) {
        return (0.0, 0.0, 0.0);
    }

    let mut count: u64 = 0;
    let mut sum_x = 0.0_f64;
    let mut sum_y = 0.0_f64;

    for row in 0..height {
        let row_offset = row * width;
        let row_slice = &alpha[row_offset..row_offset + width];
        let y = row as f64;
        for (col, &value) in row_slice.iter().enumerate() {
            if value > 0 {
                count += 1;
                sum_x += col as f64;
                sum_y += y;
            }
        }
    }

    if count < 2 {
        return (0.0, 0.0, 0.0);
    }

    let n = count as f64;
    let mean_x = sum_x / n;
    let mean_y = sum_y / n;

    let mut s_xx = 0.0_f64;
    let mut s_yy = 0.0_f64;
    let mut s_xy = 0.0_f64;

    for row in 0..height {
        let row_offset = row * width;
        let row_slice = &alpha[row_offset..row_offset + width];
        let dy = row as f64 - mean_y;
        for (col, &value) in row_slice.iter().enumerate() {
            if value > 0 {
                let dx = col as f64 - mean_x;
                s_xx += dx * dx;
                s_yy += dy * dy;
                s_xy += dx * dy;
            }
        }
    }

    let denom = n - 1.0;
    let a = s_xx / denom;
    let b = s_xy / denom;
    let c = s_yy / denom;

    // Largest eigenvalue of 2x2 symmetric matrix [[a, b], [b, c]].
    let trace = a + c;
    let diff = a - c;
    let disc = (diff * diff + 4.0 * b * b).sqrt();
    let lambda_max = 0.5 * (trace + disc);

    let (vx, vy) = if b.abs() > 1e-15 {
        let (rx, ry) = if a >= c {
            (lambda_max - c, b)
        } else {
            (b, lambda_max - a)
        };
        let norm = (rx * rx + ry * ry).sqrt();
        if norm > 0.0 {
            (rx / norm, ry / norm)
        } else {
            (1.0, 0.0)
        }
    } else if a >= c {
        (1.0, 0.0)
    } else {
        (0.0, 1.0)
    };

    let (ux, uy) = (-vy, vx);

    let mut major_min = f64::INFINITY;
    let mut major_max = f64::NEG_INFINITY;
    let mut minor_min = f64::INFINITY;
    let mut minor_max = f64::NEG_INFINITY;

    for row in 0..height {
        let row_offset = row * width;
        let row_slice = &alpha[row_offset..row_offset + width];
        let y = row as f64;
        for (col, &value) in row_slice.iter().enumerate() {
            if value > 0 {
                let x = col as f64;
                let proj_major = x * vx + y * vy;
                let proj_minor = x * ux + y * uy;
                if proj_major < major_min {
                    major_min = proj_major;
                }
                if proj_major > major_max {
                    major_max = proj_major;
                }
                if proj_minor < minor_min {
                    minor_min = proj_minor;
                }
                if proj_minor > minor_max {
                    minor_max = proj_minor;
                }
            }
        }
    }

    let mut major = major_max - major_min;
    let mut minor = minor_max - minor_min;
    let angle = vy.atan2(vx).to_degrees().rem_euclid(180.0);
    if minor > major {
        std::mem::swap(&mut major, &mut minor);
    }
    (major, minor, angle)
}
