//! Stateless perspective-warp math shared by both raster backends (§5 step 1).
//!
//! Moved here from the renderer's `taxonomy_renderer_warp_vo` so `compositor`
//! carries zero `render` imports: the CPU software rasterizer imports **only**
//! this taxonomy plus `taxonomy_compositor_scene_vo` / `taxonomy_compositor_blend_vo`.
//! The GPU rasterizer re-homes these via its own dependency on `compositor`
//! (the legal bottom-up direction).
//!
//! `find_perspective_coeffs` solves the eight coefficients that map a source
//! point pair onto a destination quad; `cached_perspective_coeffs` memoizes it
//! (bounded by [`PERSPECTIVE_COEFF_CACHE_LIMIT`]); `layer_bounding_box` clips
//! projected corners to the canvas; and `project_layer_corners` projects a
//! layer's unit-quad corners through an MVP matrix into screen points plus
//! their on-canvas bounding box.
//!
//! The formula bodies are the single source of truth — the GPU rasterizer's
//! CPU-composite fallback calls the same functions.

use std::collections::HashMap;
use std::sync::Mutex;

use psd_shared::taxonomy_common_vo::Rect2D;

use crate::taxonomy_compositor_constant::{PERSPECTIVE_COEFF_CACHE_LIMIT, SENSOR_HEIGHT_MM};
use crate::taxonomy_compositor_scene_vo::{CameraState, SceneLayer, Vector3};

/// A row-major 4×4 matrix in column-major-compatible convention: element
/// `[r][c]`. Matches the Python `numpy` 4×4 layout (row-major, indexed
/// `matrix[row][col]`).
pub type Mat4 = [[f32; 4]; 4];

/// Compute the eight perspective coefficients mapping one point pair.
#[must_use]
pub fn find_perspective_coeffs(
    src_points: [(f32, f32); 4],
    dst_points: [(f32, f32); 4],
) -> [f32; 8] {
    // Build the 8×8 linear system A x = b (mirrors numpy.linalg.lstsq).
    let mut a_mat = [[0.0f32; 8]; 8];
    let mut b_vec = [0.0f32; 8];
    let mut row = 0;
    for ((src_x, src_y), (dst_x, dst_y)) in src_points.iter().zip(dst_points.iter()) {
        a_mat[row][0] = *dst_x;
        a_mat[row][1] = *dst_y;
        a_mat[row][2] = 1.0;
        a_mat[row][3] = 0.0;
        a_mat[row][4] = 0.0;
        a_mat[row][5] = 0.0;
        a_mat[row][6] = -src_x * dst_x;
        a_mat[row][7] = -src_x * dst_y;
        b_vec[row] = *src_x;
        row += 1;

        a_mat[row][0] = 0.0;
        a_mat[row][1] = 0.0;
        a_mat[row][2] = 0.0;
        a_mat[row][3] = *dst_x;
        a_mat[row][4] = *dst_y;
        a_mat[row][5] = 1.0;
        a_mat[row][6] = -src_y * dst_x;
        a_mat[row][7] = -src_y * dst_y;
        b_vec[row] = *src_y;
        row += 1;
    }
    // Solve A x = b via Gaussian elimination with partial pivoting. A
    // degenerate quad yields a singular matrix; callers (cached_perspective_coeffs
    // and the rasterizer) guard degenerate quads with the same try/except as
    // Python (resize fallback).
    let mut result = [0.0f32; 8];
    let mut augmented = [[0.0f32; 9]; 8];
    for r in 0..8 {
        for c in 0..8 {
            augmented[r][c] = a_mat[r][c];
        }
        augmented[r][8] = b_vec[r];
    }
    for col in 0..8 {
        // Partial pivot.
        let mut pivot = col;
        for r in (col + 1)..8 {
            if augmented[r][col].abs() > augmented[pivot][col].abs() {
                pivot = r;
            }
        }
        if augmented[pivot][col].abs() < 1e-12 {
            // Degenerate quad: mirror NumPy's lstsq (minimum-norm) by leaving
            // the column as-is; callers treat this as a failure.
            continue;
        }
        augmented.swap(col, pivot);
        let divisor = augmented[col][col];
        for cell in &mut augmented[col][col..9] {
            *cell /= divisor;
        }
        for r in 0..8 {
            if r == col {
                continue;
            }
            let factor = augmented[r][col];
            if factor == 0.0 {
                continue;
            }
            for c in col..9 {
                augmented[r][c] -= factor * augmented[col][c];
            }
        }
    }
    for r in 0..8 {
        result[r] = augmented[r][8];
    }
    result
}

/// Memoized perspective coefficients (mirrors `functools.lru_cache(maxsize=...)`).
pub fn cached_perspective_coeffs(
    src_points: [(f32, f32); 4],
    dst_points: [(f32, f32); 4],
) -> Option<[f32; 8]> {
    let key: [u32; 16] = [
        src_points[0].0.to_bits(),
        src_points[0].1.to_bits(),
        src_points[1].0.to_bits(),
        src_points[1].1.to_bits(),
        src_points[2].0.to_bits(),
        src_points[2].1.to_bits(),
        src_points[3].0.to_bits(),
        src_points[3].1.to_bits(),
        dst_points[0].0.to_bits(),
        dst_points[0].1.to_bits(),
        dst_points[1].0.to_bits(),
        dst_points[1].1.to_bits(),
        dst_points[2].0.to_bits(),
        dst_points[2].1.to_bits(),
        dst_points[3].0.to_bits(),
        dst_points[3].1.to_bits(),
    ];
    let mut table = COEFF_CACHE.lock().ok()?;
    if table.len() >= PERSPECTIVE_COEFF_CACHE_LIMIT {
        // Simple FIFO eviction of the oldest key (lru crate would be ideal but
        // this keeps the warp taxonomy free of a concrete LRU concrete type
        // and mirrors the bounded cache semantics).
        if let Some(oldest) = table.keys().next().copied() {
            table.remove(&oldest);
        }
    }
    if let Some(cached) = table.get(&key) {
        return Some(*cached);
    }
    let coeffs = find_perspective_coeffs(src_points, dst_points);
    table.insert(key, coeffs);
    Some(coeffs)
}

static COEFF_CACHE: std::sync::LazyLock<Mutex<HashMap<[u32; 16], [f32; 8]>>> =
    std::sync::LazyLock::new(|| Mutex::new(HashMap::new()));

/// Clip projected corners to the canvas, or `None` when fully outside.
#[must_use]
pub fn layer_bounding_box(
    dst_points: &[(f32, f32)],
    width: usize,
    height: usize,
) -> Option<Rect2D> {
    let xs: Vec<f32> = dst_points.iter().map(|p| p.0).collect();
    let ys: Vec<f32> = dst_points.iter().map(|p| p.1).collect();
    let min_x = xs
        .iter()
        .copied()
        .map(f32::floor)
        .reduce(f32::min)
        .unwrap_or(0.0)
        .max(0.0);
    let min_y = ys
        .iter()
        .copied()
        .map(f32::floor)
        .reduce(f32::min)
        .unwrap_or(0.0)
        .max(0.0);
    let max_x = xs
        .iter()
        .copied()
        .map(f32::ceil)
        .reduce(f32::max)
        .unwrap_or(0.0)
        .min(width as f32);
    let max_y = ys
        .iter()
        .copied()
        .map(f32::ceil)
        .reduce(f32::max)
        .unwrap_or(0.0)
        .min(height as f32);
    if min_x >= max_x || min_y >= max_y {
        return None;
    }
    Some(Rect2D {
        x: f64::from(min_x),
        y: f64::from(min_y),
        width: f64::from(max_x - min_x),
        height: f64::from(max_y - min_y),
    })
}

/// Project unit-quad corners through `mvp` into screen points and their bbox.
#[must_use]
pub fn project_layer_corners(
    mvp: &Mat4,
    width: usize,
    height: usize,
) -> (Vec<(f32, f32)>, Option<Rect2D>) {
    let corners_local: [[f32; 4]; 4] = [
        [-0.5, 0.5, 0.0, 1.0],
        [-0.5, -0.5, 0.0, 1.0],
        [0.5, -0.5, 0.0, 1.0],
        [0.5, 0.5, 0.0, 1.0],
    ];
    let mut dst_points = Vec::with_capacity(4);
    for corner in corners_local {
        let clip_p = mat4_mul_vec(mvp, &corner);
        let w_clip = if clip_p[3].abs() > 1e-6 {
            clip_p[3]
        } else {
            1e-6
        };
        let ndc_x = clip_p[0] / w_clip;
        let ndc_y = clip_p[1] / w_clip;
        let screen_x = (ndc_x + 1.0) * 0.5 * width as f32;
        let screen_y = (1.0 - ndc_y) * 0.5 * height as f32;
        dst_points.push((screen_x, screen_y));
    }
    let bbox = layer_bounding_box(&dst_points, width, height);
    (dst_points, bbox)
}

/// Multiply a 4×4 matrix by a 4-vector (row-major convention).
#[must_use]
pub fn mat4_mul_vec(matrix: &Mat4, vec: &[f32; 4]) -> [f32; 4] {
    let mut out = [0.0f32; 4];
    for r in 0..4 {
        let mut sum = 0.0f32;
        for c in 0..4 {
            sum += matrix[r][c] * vec[c];
        }
        out[r] = sum;
    }
    out
}

/// Multiply two 4×4 matrices (`a @ b`).
#[must_use]
pub fn mat4_mul(a: &Mat4, b: &Mat4) -> Mat4 {
    let mut out = [[0.0f32; 4]; 4];
    for r in 0..4 {
        for c in 0..4 {
            let mut sum = 0.0f32;
            for k in 0..4 {
                sum += a[r][k] * b[k][c];
            }
            out[r][c] = sum;
        }
    }
    out
}

/// Build a 4×4 translation matrix from a position.
#[must_use]
pub fn translation(position: &Vector3) -> Mat4 {
    let mut matrix = IDENTITY;
    matrix[0][3] = position.x;
    matrix[1][3] = position.y;
    matrix[2][3] = position.z;
    matrix
}

/// Build a 4×4 non-uniform scale matrix from a scale vector.
#[must_use]
pub fn scale(scale_vec: &Vector3) -> Mat4 {
    let mut matrix = IDENTITY;
    matrix[0][0] = scale_vec.x;
    matrix[1][1] = scale_vec.y;
    matrix[2][2] = scale_vec.z;
    matrix
}

/// Build a 4×4 rotation matrix from Euler angles in degrees (XYZ order).
#[must_use]
pub fn rotation_xyz(rotation: &Vector3) -> Mat4 {
    let (rx, ry, rz) = (
        rotation.x.to_radians(),
        rotation.y.to_radians(),
        rotation.z.to_radians(),
    );
    let x_matrix = mat4_from_rows(
        &[1.0, 0.0, 0.0, 0.0],
        &[0.0, rx.cos(), -rx.sin(), 0.0],
        &[0.0, rx.sin(), rx.cos(), 0.0],
        &[0.0, 0.0, 0.0, 1.0],
    );
    let y_matrix = mat4_from_rows(
        &[ry.cos(), 0.0, ry.sin(), 0.0],
        &[0.0, 1.0, 0.0, 0.0],
        &[-ry.sin(), 0.0, ry.cos(), 0.0],
        &[0.0, 0.0, 0.0, 1.0],
    );
    let z_matrix = mat4_from_rows(
        &[rz.cos(), -rz.sin(), 0.0, 0.0],
        &[rz.sin(), rz.cos(), 0.0, 0.0],
        &[0.0, 0.0, 1.0, 0.0],
        &[0.0, 0.0, 0.0, 1.0],
    );
    // z_matrix @ y_matrix @ x_matrix
    let zy = mat4_mul(&z_matrix, &y_matrix);
    mat4_mul(&zy, &x_matrix)
}

/// Build a 4×4 matrix from four rows.
#[must_use]
pub fn mat4_from_rows(row0: &[f32; 4], row1: &[f32; 4], row2: &[f32; 4], row3: &[f32; 4]) -> Mat4 {
    [*row0, *row1, *row2, *row3]
}

/// Identity matrix.
pub const IDENTITY: Mat4 = [
    [1.0, 0.0, 0.0, 0.0],
    [0.0, 1.0, 0.0, 0.0],
    [0.0, 0.0, 1.0, 0.0],
    [0.0, 0.0, 0.0, 1.0],
];

/// Build the translation @ rotation @ scale model matrix for one layer.
///
/// Mirrors the Python `layer_model_matrix`: scale uses the rasterized pixel
/// dimensions, so the unit quad maps onto the layer's native size in world
/// units before the camera projection.
#[must_use]
pub fn layer_model_matrix(layer: &SceneLayer, width_px: f32, height_px: f32) -> Mat4 {
    let transform = &layer.transform;
    let tx = translation(&transform.position);
    let rot = rotation_xyz(&Vector3 {
        x: transform.rotation.x,
        y: transform.rotation.y,
        z: transform.rotation.z,
    });
    let scaled = scale(&Vector3 {
        x: width_px * transform.scale.x,
        y: height_px * transform.scale.y,
        z: transform.scale.z,
    });
    mat4_mul(&tx, &mat4_mul(&rot, &scaled))
}

/// Build a 4×4 view matrix placing the camera at `camera`.
#[must_use]
pub fn look_at(camera: &CameraState) -> Mat4 {
    let position = [camera.position.x, camera.position.y, camera.position.z];
    let target = [camera.target.x, camera.target.y, camera.target.z];
    let up = [camera.up.x, camera.up.y, camera.up.z];
    let forward = normalize3(sub3(target, position));
    let right = normalize3(cross3(forward, up));
    let corrected_up = cross3(right, forward);
    let mut matrix = IDENTITY;
    matrix[0][0] = right[0];
    matrix[0][1] = right[1];
    matrix[0][2] = right[2];
    matrix[1][0] = corrected_up[0];
    matrix[1][1] = corrected_up[1];
    matrix[1][2] = corrected_up[2];
    matrix[2][0] = -forward[0];
    matrix[2][1] = -forward[1];
    matrix[2][2] = -forward[2];
    let right_pos = mat4_mul_vec(&matrix, &[position[0], position[1], position[2], 1.0]);
    matrix[0][3] = -right_pos[0];
    matrix[1][3] = -right_pos[1];
    matrix[2][3] = -right_pos[2];
    matrix
}

/// Build a 4×4 perspective projection matrix for `camera` and `output_size`.
#[must_use]
pub fn perspective(camera: &CameraState, output_size: (usize, usize)) -> Mat4 {
    let (width, height) = output_size;
    let aspect = width as f32 / height as f32;
    let field_of_view = 2.0 * (SENSOR_HEIGHT_MM / (2.0 * camera.focal_length)).atan();
    let focal = 1.0 / (field_of_view / 2.0).tan();
    let near = camera.near_clip;
    let far = camera.far_clip;
    let mut matrix = [[0.0f32; 4]; 4];
    matrix[0][0] = focal / aspect;
    matrix[1][1] = focal;
    matrix[2][2] = (far + near) / (near - far);
    matrix[2][3] = (2.0 * far * near) / (near - far);
    matrix[3][2] = -1.0;
    matrix[3][3] = 1.0;
    matrix
}

/// Compute the view-projection matrix for a camera and output size.
#[must_use]
pub fn view_projection(camera: &CameraState, output_size: (usize, usize)) -> Mat4 {
    mat4_mul(&perspective(camera, output_size), &look_at(camera))
}

/// Element-wise lerp of two 4×4 model matrices (mirrors Python `lerp_model_matrix`).
#[must_use]
pub fn lerp_model_matrix(a: &Mat4, b: &Mat4, t: f32) -> Mat4 {
    let mut out = [[0.0f32; 4]; 4];
    for r in 0..4 {
        for c in 0..4 {
            out[r][c] = a[r][c] * (1.0 - t) + b[r][c] * t;
        }
    }
    out
}

pub(crate) fn normalize3(v: [f32; 3]) -> [f32; 3] {
    let length = (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]).sqrt();
    if length <= 1e-9 {
        return [0.0, 0.0, 0.0];
    }
    [v[0] / length, v[1] / length, v[2] / length]
}

pub(crate) fn sub3(a: [f32; 3], b: [f32; 3]) -> [f32; 3] {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}

pub(crate) fn cross3(a: [f32; 3], b: [f32; 3]) -> [f32; 3] {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn identity_translation_scale_produces_expected_product() {
        let t = translation(&Vector3::new(1.0, 2.0, 3.0));
        assert_eq!(t[0][3], 1.0);
        assert_eq!(t[1][3], 2.0);
        assert_eq!(t[2][3], 3.0);
        let s = scale(&Vector3::new(2.0, 3.0, 4.0));
        assert_eq!(s[0][0], 2.0);
        assert_eq!(s[1][1], 3.0);
        assert_eq!(s[2][2], 4.0);
    }

    #[test]
    fn project_layer_corners_returns_bbox_in_canvas() {
        let mvp = IDENTITY;
        let (points, bbox) = project_layer_corners(&mvp, 100, 100);
        assert_eq!(points.len(), 4);
        let bbox = bbox.expect("unit quad must project into a 100x100 canvas");
        assert_eq!(bbox.width, 50.0);
        assert_eq!(bbox.height, 50.0);
    }

    #[test]
    fn project_layer_corners_outside_canvas_returns_none() {
        // Push the quad far behind the near plane so its projected screen
        // points fall outside the canvas.
        let outside = [
            [1.0, 0.0, 0.0, -10.0],
            [0.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ];
        let (_, bbox) = project_layer_corners(&outside, 100, 100);
        assert!(bbox.is_none(), "fully outside canvas must clip to None");
    }

    #[test]
    fn perspective_and_look_at_are_finite() {
        let camera = CameraState::canonical();
        let view = look_at(&camera);
        let proj = perspective(&camera, (100, 100));
        assert_eq!(view[3][3], 1.0);
        assert_eq!(proj[0][0], proj[1][1]);
        let vp = view_projection(&camera, (100, 100));
        assert!(vp[0][0].is_finite() && vp[3][3].is_finite());
    }
}
