//! CPU software rasterizer for 2.5D scene frames (§5 step 1 applied).
//!
//! Mirrors `modules/compositor/src/utility_software_rasterizer.py` **after the
//! §5 cycle break**: this utility imports **only** `compositor` taxonomy
//! (`taxonomy_compositor_scene_vo`, `taxonomy_compositor_blend_vo`) — the
//! warp-matrix math and the model matrix / `look_at` / `perspective` helpers
//! live in this same file (former `utility_compositor_warp` module, folded in
//! for AES201: utility modules must not import from each other), never in
//! `render`. Zero `render` imports anywhere in this file.

use image::{DynamicImage, ImageBuffer, Rgba};

use crate::taxonomy_compositor_blend_vo::blend_nonnormal;
use crate::taxonomy_compositor_constant::SENSOR_HEIGHT_MM;
use crate::taxonomy_compositor_scene_vo::{CameraState, SceneFrame, SceneLayer, Vector3};
use crate::taxonomy_compositor_vo::InteractionSpriteVO;
use crate::taxonomy_compositor_vo::{IDENTITY, Mat4};
use psd_shared::taxonomy_common_vo::Rect2D;

/// Compute the eight perspective coefficients mapping one point pair.
#[must_use]
pub fn find_perspective_coeffs(
    src_points: [(f32, f32); 4],
    dst_points: [(f32, f32); 4],
) -> [f32; 8] {
    solve_perspective_coeffs(src_points, dst_points).unwrap_or([0.0f32; 8])
}

/// Solve perspective coefficients, returning `None` on a degenerate (singular)
/// quad. Stateless pure variant of [`find_perspective_coeffs`] that preserves
/// the `Option` so callers can guard the degenerate case.
#[must_use]
pub fn solve_perspective_coeffs(
    src_points: [(f32, f32); 4],
    dst_points: [(f32, f32); 4],
) -> Option<[f32; 8]> {
    solve_perspective_coeffs_inner(src_points, dst_points)
}

fn solve_perspective_coeffs_inner(
    src_points: [(f32, f32); 4],
    dst_points: [(f32, f32); 4],
) -> Option<[f32; 8]> {
    let mut a_mat = [[0.0f32; 8]; 8];
    let mut b_vec = [0.0f32; 8];
    let mut row = 0;
    for (dst, src) in dst_points.iter().zip(src_points.iter()) {
        let (dst_x, dst_y) = *dst;
        let (src_x, src_y) = src;
        a_mat[row][0] = dst_x;
        a_mat[row][1] = dst_y;
        a_mat[row][2] = 1.0;
        a_mat[row][6] = -src_x * dst_x;
        a_mat[row][7] = -src_x * dst_y;
        b_vec[row] = *src_x;
        row += 1;

        a_mat[row][3] = dst_x;
        a_mat[row][4] = dst_y;
        a_mat[row][5] = 1.0;
        a_mat[row][6] = -src_y * dst_x;
        a_mat[row][7] = -src_y * dst_y;
        b_vec[row] = *src_y;
        row += 1;
    }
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
            // Degenerate quad: singular system.
            return None;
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
    Some(result)
}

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
        z: height_px * transform.scale.z,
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

fn normalize3(v: [f32; 3]) -> [f32; 3] {
    let length = (v[0] * v[0] + v[1] * v[1] + v[2] * v[2]).sqrt();
    if length <= 1e-9 {
        return [0.0, 0.0, 0.0];
    }
    [v[0] / length, v[1] / length, v[2] / length]
}

fn sub3(a: [f32; 3], b: [f32; 3]) -> [f32; 3] {
    [a[0] - b[0], a[1] - b[1], a[2] - b[2]]
}

fn cross3(a: [f32; 3], b: [f32; 3]) -> [f32; 3] {
    [
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    ]
}

/// Perspective-warp `image` into its bounding box `(min_x, min_y, max_x, max_y)`.
///
/// Returns `None` when the projected quad is degenerate (singular perspective
/// system).
fn warp_to_bbox(
    image: &ImageBuffer<Rgba<u8>, Vec<u8>>,
    dst_points: &[(f32, f32)],
    bbox: (u32, u32, u32, u32),
) -> Option<ImageBuffer<Rgba<u8>, Vec<u8>>> {
    let (min_x, min_y, max_x, max_y) = bbox;
    let region_w = max_x.saturating_sub(min_x).max(1);
    let region_h = max_y.saturating_sub(min_y).max(1);
    let src_points = [
        (0.0, 0.0),
        (0.0, image.height() as f32),
        (image.width() as f32, image.height() as f32),
        (image.width() as f32, 0.0),
    ];
    let dst_points_box: Vec<(f32, f32)> = dst_points
        .iter()
        .map(|(x, y)| (x - min_x as f32, y - min_y as f32))
        .collect();
    let coeffs = solve_perspective_coeffs(
        src_points,
        [
            dst_points_box[0],
            dst_points_box[1],
            dst_points_box[2],
            dst_points_box[3],
        ],
    )?;
    Some(perspective_warp(image, &coeffs, region_w, region_h))
}

/// Apply perspective warp with bilinear sampling to `image`.
///
/// Implements the same math Pillow's `Image.Transform.PERSPECTIVE` uses:
/// `coeffs` maps destination pixel `(x, y)` to source coordinate
/// `((a*x + b*y + c) / (g*x + h*y + 1), (d*x + e*y + f) / (g*x + h*y + 1))`,
/// sampled bilinearly.
#[must_use]
pub fn perspective_warp(
    image: &ImageBuffer<Rgba<u8>, Vec<u8>>,
    coeffs: &[f32; 8],
    width: u32,
    height: u32,
) -> ImageBuffer<Rgba<u8>, Vec<u8>> {
    let (a, b, c, d, e, f, g, h) = (
        coeffs[0], coeffs[1], coeffs[2], coeffs[3], coeffs[4], coeffs[5], coeffs[6], coeffs[7],
    );
    let mut out = ImageBuffer::new(width, height);
    let (src_w, src_h) = (image.width() as f32, image.height() as f32);
    for y in 0..height {
        for x in 0..width {
            let dst_x = x as f32;
            let dst_y = y as f32;
            let denom = g * dst_x + h * dst_y + 1.0;
            if denom.abs() < 1e-12 {
                out.put_pixel(x, y, Rgba([0, 0, 0, 0]));
                continue;
            }
            let src_x = (a * dst_x + b * dst_y + c) / denom;
            let src_y = (d * dst_x + e * dst_y + f) / denom;
            if src_x < -0.5 || src_y < -0.5 || src_x > src_w + 0.5 || src_y > src_h + 0.5 {
                // Outside source quad — transparent.
                out.put_pixel(x, y, Rgba([0, 0, 0, 0]));
                continue;
            }
            let px = bilinear_sample(image, src_x, src_y);
            out.put_pixel(x, y, px);
        }
    }
    out
}

fn bilinear_sample(image: &ImageBuffer<Rgba<u8>, Vec<u8>>, src_x: f32, src_y: f32) -> Rgba<u8> {
    let (w, h) = (image.width() as i32, image.height() as i32);
    let x0 = src_x.floor() as i32;
    let y0 = src_y.floor() as i32;
    let fx = src_x - x0 as f32;
    let fy = src_y - y0 as f32;
    let mut acc = [0.0f32; 4];
    let corners = [
        (x0, y0, (1.0 - fx) * (1.0 - fy)),
        (x0 + 1, y0, fx * (1.0 - fy)),
        (x0, y0 + 1, (1.0 - fx) * fy),
        (x0 + 1, y0 + 1, fx * fy),
    ];
    for (cx, cy, weight) in corners {
        if weight == 0.0 {
            continue;
        }
        if cx < 0 || cy < 0 || cx >= w || cy >= h {
            continue;
        }
        let p = image.get_pixel(cx as u32, cy as u32);
        for i in 0..4 {
            acc[i] += p[i] as f32 * weight;
        }
    }
    Rgba([
        acc[0].round().clamp(0.0, 255.0) as u8,
        acc[1].round().clamp(0.0, 255.0) as u8,
        acc[2].round().clamp(0.0, 255.0) as u8,
        acc[3].round().clamp(0.0, 255.0) as u8,
    ])
}

/// Alpha-composite `src` onto `dst` at `dest` (source-over, straight alpha).
pub fn alpha_composite(
    dst: &mut ImageBuffer<Rgba<u8>, Vec<u8>>,
    src: &ImageBuffer<Rgba<u8>, Vec<u8>>,
    dest: (u32, u32),
) {
    alpha_composite_signed(dst, src, (dest.0 as i32, dest.1 as i32));
}

fn alpha_composite_signed(
    dst: &mut ImageBuffer<Rgba<u8>, Vec<u8>>,
    src: &ImageBuffer<Rgba<u8>, Vec<u8>>,
    dest: (i32, i32),
) {
    let (dest_x, dest_y) = dest;
    let dst_w = dst.width() as i32;
    let dst_h = dst.height() as i32;
    for y in 0..src.height() {
        for x in 0..src.width() {
            let px = dest_x + x as i32;
            let py = dest_y + y as i32;
            if px < 0 || py < 0 || px >= dst_w || py >= dst_h {
                continue;
            }
            let (px, py) = (px as u32, py as u32);
            let s = src.get_pixel(x, y);
            let s_a = s[3] as f32 / 255.0;
            if s_a <= 0.0 {
                continue;
            }
            if s_a >= 1.0 {
                dst.put_pixel(px, py, *s);
                continue;
            }
            let d = *dst.get_pixel(px, py);
            let d_a = d[3] as f32 / 255.0;
            let out_a = s_a + d_a * (1.0 - s_a);
            if out_a <= 0.0 {
                dst.put_pixel(px, py, Rgba([0, 0, 0, 0]));
                continue;
            }
            let out_r = (s[0] as f32 * s_a + d[0] as f32 * d_a * (1.0 - s_a)) / out_a;
            let out_g = (s[1] as f32 * s_a + d[1] as f32 * d_a * (1.0 - s_a)) / out_a;
            let out_b = (s[2] as f32 * s_a + d[2] as f32 * d_a * (1.0 - s_a)) / out_a;
            dst.put_pixel(
                px,
                py,
                Rgba([
                    out_r.round().clamp(0.0, 255.0) as u8,
                    out_g.round().clamp(0.0, 255.0) as u8,
                    out_b.round().clamp(0.0, 255.0) as u8,
                    (out_a * 255.0).round().clamp(0.0, 255.0) as u8,
                ]),
            );
        }
    }
}

/// Composite an interaction sprite bundle (cursor + brush ring) onto `canvas`.
pub fn composite_interaction_sprites(
    canvas: &mut ImageBuffer<Rgba<u8>, Vec<u8>>,
    sprites: &InteractionSpriteVO,
) {
    if let Some(cursor) = &sprites.cursor_image {
        let dest = (
            (sprites.cursor_position.0 - cursor.width() as f32 / 2.0).round() as i32,
            (sprites.cursor_position.1 - cursor.height() as f32 / 2.0).round() as i32,
        );
        alpha_composite_signed(canvas, cursor, dest);
    }
    if let Some(brush) = &sprites.brush_image {
        let dest = (
            (sprites.brush_position.0 - brush.width() as f32 / 2.0).round() as i32,
            (sprites.brush_position.1 - brush.height() as f32 / 2.0).round() as i32,
        );
        alpha_composite_signed(canvas, brush, dest);
    }
}

/// Resolve one layer's pixels.
///
/// Inline image data wins over the texture path; path loads are LRU-cached by
/// the surface manager in the Python shape (here the caller wires the cache
/// through [`SurfaceImageResolver`] when present). Falls back to a
/// transparent 1×1 placeholder so a transiently unreadable texture degrades
/// gracefully instead of failing the frame.
pub fn resolve_layer_pixels(
    layer: &crate::taxonomy_compositor_scene_vo::SceneLayer,
) -> image::RgbaImage {
    if let Some(inline) = layer.pixels_ref() {
        let mut image = inline.clone();
        apply_mask_and_opacity(&mut image, layer);
        return image;
    }
    if !layer.texture_path.is_empty()
        && let Ok(loaded) = image::open(&layer.texture_path)
    {
        let mut rgba = loaded.to_rgba8();
        apply_mask_and_opacity(&mut rgba, layer);
        return rgba;
    }
    blank_texture()
}

/// The blank placeholder — one shared transparent 1×1 image used for missing
/// textures (mirrors the Python `BLANK_TEXTURE` degradation marker).
#[must_use]
pub fn blank_texture() -> image::RgbaImage {
    ImageBuffer::from_fn(1, 1, |_, _| Rgba([0, 0, 0, 0]))
}

/// Composite the layer mask into alpha, then scale alpha by opacity.
///
/// Mirrors the Python `apply_mask_and_opacity`. A missing or corrupt mask
/// sidecar degrades to "no mask" instead of failing the frame.
pub fn apply_mask_and_opacity(
    image: &mut image::RgbaImage,
    layer: &crate::taxonomy_compositor_scene_vo::SceneLayer,
) {
    if let Some(mask_path) = &layer.mask_texture_path {
        let mask_file = std::path::Path::new(mask_path);
        if mask_file.is_file()
            && let Ok(loaded) = image::open(mask_path)
        {
            let mut mask = loaded.to_luma8();
            if mask.dimensions() != image.dimensions() {
                // LANCZOS-equivalent resize via the image crate resize.
                mask = {
                    let dyn_img: DynamicImage = DynamicImage::ImageLuma8(mask);
                    dyn_img
                        .resize_exact(
                            image.width(),
                            image.height(),
                            image::imageops::FilterType::Lanczos3,
                        )
                        .to_luma8()
                };
            }
            for (x, y, pixel) in image.enumerate_pixels_mut() {
                let mask_alpha = mask.get_pixel(x, y)[0];
                pixel[3] = pixel[3].min(mask_alpha);
            }
        }
    }
    if layer.opacity < 1.0 {
        let lut: Vec<u8> = (0..=255)
            .map(|i| (i as f32 * layer.opacity).round().clamp(0.0, 255.0) as u8)
            .collect();
        for pixel in image.pixels_mut() {
            pixel[3] = lut[pixel[3] as usize];
        }
    }
}

/// Rasterize one visible layer onto the canvas (project, clip, warp).
fn rasterize_visible_layer(
    canvas: &mut ImageBuffer<Rgba<u8>, Vec<u8>>,
    layer: &crate::taxonomy_compositor_scene_vo::SceneLayer,
    view: &Mat4,
    projection: &Mat4,
    width: usize,
    height: usize,
    surface_manager: Option<&dyn crate::taxonomy_compositor_scene_vo::SurfaceImageResolver>,
) {
    let image = match surface_manager {
        Some(manager) => manager.resolve_layer_image(layer),
        None => resolve_layer_pixels(layer),
    };
    let (width_px, height_px) = (image.width() as f32, image.height() as f32);
    let model = layer_model_matrix(layer, width_px, height_px);
    let mvp = mat4_mul(projection, &mat4_mul(view, &model));
    let (dst_points, bbox_opt) = project_layer_corners(&mvp, width, height);
    let Some(bbox) = bbox_opt else {
        return;
    };
    let min_x = bbox.x.max(0.0).floor() as u32;
    let min_y = bbox.y.max(0.0).floor() as u32;
    let max_x = (bbox.x + bbox.width).max(0.0).ceil() as u32;
    let max_y = (bbox.y + bbox.height).max(0.0).ceil() as u32;
    let bbox_u32 = (min_x, min_y, max_x, max_y);
    if layer.blend_mode != "normal" {
        let region_w = max_x.saturating_sub(min_x).max(1);
        let region_h = max_y.saturating_sub(min_y).max(1);
        // Extract the canvas region.
        let mut region = ImageBuffer::new(region_w, region_h);
        for y in 0..region_h {
            for x in 0..region_w {
                if min_x + x < canvas.width() && min_y + y < canvas.height() {
                    region.put_pixel(x, y, *canvas.get_pixel(min_x + x, min_y + y));
                }
            }
        }
        let warped = warp_to_bbox(&image, &dst_points, bbox_u32).unwrap_or_else(|| {
            image::imageops::resize(
                &image,
                region_w,
                region_h,
                image::imageops::FilterType::Triangle,
            )
        });
        if let Ok(blended) = blend_nonnormal(&region, &warped, &layer.blend_mode) {
            for y in 0..blended.height() {
                for x in 0..blended.width() {
                    let cx = min_x + x;
                    let cy = min_y + y;
                    if cx < canvas.width() && cy < canvas.height() {
                        canvas.put_pixel(cx, cy, *blended.get_pixel(x, y));
                    }
                }
            }
        }
    } else if let Some(warped) = warp_to_bbox(&image, &dst_points, bbox_u32) {
        alpha_composite(canvas, &warped, (min_x, min_y));
    }
}

/// Rasterize every visible layer of a frame onto a transparent canvas.
///
/// With a surface manager the layer pixels come from its shared cache; the
/// decoded image is composited read-only, so no copy is taken.
pub fn render_scene_software(
    scene_frame: &SceneFrame,
    surface_manager: Option<&dyn crate::taxonomy_compositor_scene_vo::SurfaceImageResolver>,
) -> image::RgbaImage {
    let (width, height) = scene_frame.output_size;
    let mut canvas = ImageBuffer::from_fn(width, height, |_, _| Rgba([0, 0, 0, 0]));
    let view = look_at(&scene_frame.camera);
    let projection = perspective(&scene_frame.camera, (width as usize, height as usize));
    for layer in &scene_frame.layers {
        if !layer.visible {
            continue;
        }
        rasterize_visible_layer(
            &mut canvas,
            layer,
            &view,
            &projection,
            width as usize,
            height as usize,
            surface_manager,
        );
    }
    canvas
}
