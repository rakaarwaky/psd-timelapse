//! Unit tests for `psd-debug` stateless visualizer primitives (AES103).

use std::collections::HashMap;

use image::{Rgba, RgbaImage};
use psd_compositor::taxonomy_design_mockup_vo::LayerImageMap;
use psd_debug::{
    DebugDomainError, SafeAreaRegionsVO, checkerboard, draw_safe_area_grid, infer_scene_bounds,
    render_debug_contact_sheet,
};

#[test]
fn infer_scene_bounds_rejects_empty_map() {
    let empty: LayerImageMap = HashMap::new();
    let err = infer_scene_bounds(&empty).expect_err("empty layer map must fail");
    assert!(matches!(err, DebugDomainError::Validation(_)));
}

#[test]
fn infer_scene_bounds_computes_union_size_and_origin() -> Result<(), Box<dyn std::error::Error>> {
    let mut map: LayerImageMap = HashMap::new();
    map.insert(
        "layer_1".to_owned(),
        (
            (10, 20, 110, 120),
            std::sync::Arc::new(RgbaImage::new(100, 100)),
        ),
    );
    map.insert(
        "layer_2".to_owned(),
        (
            (50, 10, 250, 210),
            std::sync::Arc::new(RgbaImage::new(200, 200)),
        ),
    );
    let (size, origin) = infer_scene_bounds(&map)?;
    assert_eq!(origin, (10, 10));
    assert_eq!(size, (240, 200));
    Ok(())
}

#[test]
fn checkerboard_alternates_light_and_dark_tiles() {
    let empty = checkerboard((0, 0), 0);
    assert_eq!(empty.dimensions(), (0, 0));

    let unit = checkerboard((8, 8), 0);
    assert_eq!(unit.dimensions(), (8, 8));
    assert_ne!(unit.get_pixel(0, 0), unit.get_pixel(1, 0));

    let img = checkerboard((64, 64), 32);
    assert_eq!(img.dimensions(), (64, 64));
    let p00 = img.get_pixel(0, 0);
    let p10 = img.get_pixel(32, 0);
    let p11 = img.get_pixel(32, 32);
    assert_ne!(p00, p10);
    assert_eq!(p00, p11);
}

#[test]
fn draw_safe_area_grid_modifies_canvas() {
    let mut img = checkerboard((540, 960), 32);
    let before = img.clone();
    let regions = SafeAreaRegionsVO {
        output: (0, 0, 540, 960),
        document_viewport: (32, 30, 380, 960),
        document_safe: (44, 42, 368, 948),
    };
    draw_safe_area_grid(&mut img, &regions, 5, 30.0);
    assert_ne!(img.as_raw(), before.as_raw());

    // Viewport left border at (32, 500) is tinted by DOCUMENT_VIEWPORT_OUTLINE_COLOR.
    assert_ne!(img.get_pixel(32, 500), before.get_pixel(32, 500));
    // Center crosshair intersection at ((32 + 380) / 2 = 206, (30 + 960) / 2 = 495)
    // is tinted by DEBUG_CENTER_CROSS (warm red/orange).
    let cross = img.get_pixel(206, 495);
    assert_ne!(cross, before.get_pixel(206, 495));
    assert!(
        cross[0] > cross[2],
        "crosshair pixel should be warm-toned: {cross:?}"
    );
    // Top-left debug info plate at (20, 20) is tinted by DEBUG_PLATE_FILL.
    assert_ne!(img.get_pixel(20, 20), before.get_pixel(20, 20));
}

#[test]
fn render_debug_contact_sheet_handles_empty_and_populated_frames() {
    let empty_sheet = render_debug_contact_sheet(&[], (216, 384), 34);
    assert_eq!(empty_sheet.dimensions(), (100, 100));

    let f0 = RgbaImage::from_pixel(540, 960, Rgba([200, 50, 50, 255]));
    let f1 = RgbaImage::from_pixel(540, 960, Rgba([50, 200, 50, 255]));
    let f2 = RgbaImage::from_pixel(540, 960, Rgba([50, 50, 200, 255]));

    let zero_thumb = render_debug_contact_sheet(&[(0, f0.clone())], (0, 0), 34);
    assert_eq!(zero_thumb.dimensions(), (100, 100));

    let sheet = render_debug_contact_sheet(&[(0, f0), (15, f1), (30, f2)], (216, 384), 34);
    assert_eq!(sheet.dimensions(), (216 * 3, 384 + 34));

    let center_y = 34 + 384 / 2;
    let p0 = sheet.get_pixel(108, center_y);
    let p1 = sheet.get_pixel(216 + 108, center_y);
    let p2 = sheet.get_pixel(216 * 2 + 108, center_y);
    assert!(
        p0[0] > 180 && p0[1] < 70 && p0[2] < 70,
        "panel 0 should be red: {p0:?}"
    );
    assert!(
        p1[1] > 180 && p1[0] < 70 && p1[2] < 70,
        "panel 1 should be green: {p1:?}"
    );
    assert!(
        p2[2] > 180 && p2[0] < 70 && p2[1] < 70,
        "panel 2 should be blue: {p2:?}"
    );
}
