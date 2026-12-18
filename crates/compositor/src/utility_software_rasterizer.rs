//! CPU software rasterizer for 2.5D scene frames (§5 step 1 applied).
//!
//! Mirrors `modules/compositor/src/utility_software_rasterizer.py` **after the
//! §5 cycle break**: this utility imports **only** `compositor` taxonomy
//! (`taxonomy_compositor_scene_vo`, `taxonomy_compositor_warp_vo`,
//! `taxonomy_compositor_blend_vo`) — the warp-matrix math and the model
//! matrix / `look_at` / `perspective` helpers live in
//! [`crate::taxonomy_compositor_warp_vo`], never in `render`. Zero `render`
//! imports anywhere in this file.

use image::{DynamicImage, ImageBuffer, Rgba};

use crate::taxonomy_compositor_blend_vo::blend_nonnormal;
use crate::taxonomy_compositor_scene_vo::{SceneFrame, SurfaceImageResolver};
use crate::taxonomy_compositor_vo::InteractionSpriteVO;
use crate::taxonomy_compositor_warp_vo::{
    cached_perspective_coeffs, layer_model_matrix, look_at, mat4_mul, perspective,
    project_layer_corners,
};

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
    let coeffs = cached_perspective_coeffs(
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
    view: &crate::taxonomy_compositor_warp_vo::Mat4,
    projection: &crate::taxonomy_compositor_warp_vo::Mat4,
    width: usize,
    height: usize,
    surface_manager: Option<&dyn SurfaceImageResolver>,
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
    surface_manager: Option<&dyn SurfaceImageResolver>,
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

#[cfg(test)]
mod tests {
    use super::*;
    use crate::taxonomy_compositor_scene_vo::{
        CameraState, Scale3, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
    };

    #[test]
    fn apply_mask_and_opacity_resizes_mismatched_mask_and_scales_alpha() {
        let dir = tempfile::tempdir().expect("tempdir");
        let mask_path = dir.path().join("mask.png");
        let mask_img = image::GrayImage::from_pixel(2, 2, image::Luma([128]));
        mask_img.save(&mask_path).expect("save mask");

        let mut layer = SceneLayer::new("masked", "Masked", SceneLayerKind::Design, String::new())
            .expect("layer");
        layer.mask_texture_path = Some(mask_path.to_string_lossy().into_owned());
        layer.opacity = 0.5;

        let mut img = ImageBuffer::from_pixel(4, 4, Rgba([200, 100, 50, 255]));
        apply_mask_and_opacity(&mut img, &layer);
        // min(255, 128) = 128, then * 0.5 = 64.
        assert_eq!(img.get_pixel(0, 0)[3], 64);

        // Missing/corrupt mask falls back gracefully to opacity-only scaling.
        let missing_mask = dir.path().join("missing-mask.png");
        layer.mask_texture_path = Some(missing_mask.to_string_lossy().into_owned());
        let mut img2 = ImageBuffer::from_pixel(4, 4, Rgba([200, 100, 50, 200]));
        apply_mask_and_opacity(&mut img2, &layer);
        assert_eq!(img2.get_pixel(0, 0)[3], 100);
    }

    #[test]
    fn resolve_layer_pixels_loads_from_path_or_falls_back_to_blank() {
        let dir = tempfile::tempdir().expect("tempdir");
        let tex_path = dir.path().join("layer.png");
        ImageBuffer::from_pixel(3, 3, Rgba([10u8, 20, 30, 255]))
            .save(&tex_path)
            .expect("save texture");

        let loaded_layer = SceneLayer::new(
            "disk",
            "Disk",
            SceneLayerKind::Design,
            tex_path.to_string_lossy(),
        )
        .expect("layer");
        let loaded = resolve_layer_pixels(&loaded_layer);
        assert_eq!(loaded.dimensions(), (3, 3));
        assert_eq!(loaded.get_pixel(1, 1), &Rgba([10, 20, 30, 255]));

        let missing_layer = SceneLayer::new(
            "missing",
            "Missing",
            SceneLayerKind::Design,
            dir.path().join("nope.png").to_string_lossy(),
        )
        .expect("layer");
        let fallback = resolve_layer_pixels(&missing_layer);
        assert_eq!(fallback.dimensions(), (1, 1));
        assert_eq!(fallback.get_pixel(0, 0), &Rgba([0, 0, 0, 0]));
    }

    #[test]
    fn render_scene_software_skips_hidden_and_blends_nonnormal_without_double_composite() {
        let mut base =
            SceneLayer::new("base", "Base", SceneLayerKind::Canvas, String::new()).expect("base");
        base.transform = SceneTransform::new(
            Vector3::new(0.0, 0.0, -10.0),
            Default::default(),
            Scale3::new(1.0, 1.0, 1.0),
        );
        base.image_data = Some(ImageBuffer::from_pixel(32, 32, Rgba([200, 200, 200, 128])));

        let mut hidden = SceneLayer::new("hidden", "Hidden", SceneLayerKind::Design, String::new())
            .expect("hidden");
        hidden.visible = false;
        hidden.image_data = Some(ImageBuffer::from_pixel(32, 32, Rgba([255, 0, 0, 255])));

        let mut multiply =
            SceneLayer::new("mult", "Mult", SceneLayerKind::Design, String::new()).expect("mult");
        multiply.blend_mode = "multiply".to_owned();
        multiply.image_data = Some(ImageBuffer::from_pixel(32, 32, Rgba([128, 128, 128, 255])));

        let frame = SceneFrame::new(
            vec![base, hidden, multiply],
            CameraState::canonical(),
            (32, 32),
            0,
        )
        .expect("frame");
        let out = render_scene_software(&frame, None);
        let center = out.get_pixel(16, 16);
        // Hidden red layer must not appear; center must be non-transparent and darkened by multiply.
        assert!(center[3] > 0);
        assert!(center[0] < 200);
    }

    #[test]
    fn composite_interaction_sprites_clips_negative_offsets_without_snapping() {
        let mut canvas = ImageBuffer::from_pixel(16, 16, Rgba([0, 0, 0, 255]));
        let cursor = ImageBuffer::from_pixel(6, 6, Rgba([255, 0, 0, 255]));
        let sprites = InteractionSpriteVO {
            cursor_image: Some(cursor),
            cursor_position: (0.0, 0.0),
            brush_image: None,
            brush_position: (0.0, 0.0),
            brush_radius: 4.0,
        };
        composite_interaction_sprites(&mut canvas, &sprites);
        // Centered at (0, 0) with 6x6 => covers [-3, 3), so (0..3, 0..3) is red and (4, 4) stays black.
        assert_eq!(canvas.get_pixel(0, 0), &Rgba([255, 0, 0, 255]));
        assert_eq!(canvas.get_pixel(4, 4), &Rgba([0, 0, 0, 255]));
    }
}
