//! Unit tests for `CapabilitiesPsdAdapter`, classifier, timeline calculator, and utilities.

use std::path::PathBuf;
use std::str::FromStr;

use craft_psd::PsdFile;
use psd_scripting::{
    BRUSH_DURATION, CLIP_MASK_DURATION_SECONDS, CapabilitiesLayerClassifier,
    CapabilitiesPsdAdapter, CapabilitiesTimelineCalculator, DRAG_DURATION,
    HOLD_AFTER_REVEAL_SECONDS, ILayerClassifierProtocol, INTRO_DURATION, INTRO_ZOOM_DURATION,
    IPsdInputProtocol, ITimelineCalculatorProtocol, LayerId, LayerVO, MAX_LAYER_RASTER_PIXELS,
    MotionAxis, OUTRO_DURATION, RevealStyleVO, ScriptingError, SourceDirection,
    TIMELINE_SPEED_FACTOR, ZLayer, exceeds_raster_budget, extract_bbox, oriented_extent_from_alpha,
    slugify_layer_id, tight_content_bbox_from_alpha,
};
use psd_shared::taxonomy_common_vo::{BlendMode, Bounds, Opacity};
use psd_shared::taxonomy_path_vo::PsdFilePathVO;
use sha2::{Digest, Sha256};

fn fixture_path(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name)
}

fn fixture_vo(name: &str) -> PsdFilePathVO {
    PsdFilePathVO::new(fixture_path(name).to_string_lossy().into_owned())
}

fn make_layer(name: &str, z_layer: ZLayer, width: f64, height: f64, angle: f64) -> LayerVO {
    LayerVO {
        layer_id: LayerId::new(format!("id_{name}")),
        name: name.to_owned(),
        z_layer,
        bounds: Bounds {
            x: 0.0,
            y: 0.0,
            width,
            height,
            angle_degrees: angle,
        },
        opacity: Opacity::new(1.0),
        is_visible: true,
        blend_mode: BlendMode::Normal,
        mask_texture_path: None,
    }
}

fn hash_fixture_rgba8(bytes: &[u8]) -> Vec<(usize, u32, u32, String)> {
    let psd = PsdFile::from_bytes(bytes).expect("parse fixture");
    let mut hashes = Vec::new();
    for idx in 0..psd.layers().len() {
        if let Some(layer) = psd.layer(idx)
            && let Ok(rgba) = layer.rgba8()
        {
            let mut hasher = Sha256::new();
            hasher.update(&rgba.data);
            let digest = hex::encode(hasher.finalize());
            hashes.push((idx, rgba.width, rgba.height, digest));
        }
    }
    hashes
}

#[test]
fn unit_adapter_rejects_missing_empty_and_directory_paths() {
    let adapter = CapabilitiesPsdAdapter::new();

    let missing_err = adapter
        .validate_psd(&PsdFilePathVO::new("/nonexistent/path/missing.psd"))
        .unwrap_err();
    assert!(matches!(missing_err, ScriptingError::FileNotFound { .. }));

    let empty_err = adapter
        .validate_psd(&PsdFilePathVO::new("   "))
        .unwrap_err();
    assert!(matches!(empty_err, ScriptingError::PsdValidation { .. }));

    let dir_path = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../fixtures");
    let dir_err = adapter
        .validate_psd(&PsdFilePathVO::new(dir_path.to_string_lossy().into_owned()))
        .unwrap_err();
    assert!(matches!(dir_err, ScriptingError::PsdValidation { .. }));
    assert!(dir_err.to_string().contains("directory"));
}

#[test]
fn unit_adapter_rejects_unsupported_extension() {
    let adapter = CapabilitiesPsdAdapter::new();
    let dir = tempfile::tempdir().expect("tempdir");
    let psb = dir.path().join("sample.psb");
    std::fs::write(&psb, b"8BPS").expect("write psb");
    let err = adapter
        .validate_psd(&PsdFilePathVO::new(psb.to_string_lossy().into_owned()))
        .unwrap_err();
    assert!(matches!(err, ScriptingError::PsdValidation { .. }));
}

#[test]
fn unit_adapter_rejects_corrupt_psd() {
    let adapter = CapabilitiesPsdAdapter::new();
    let err = adapter
        .validate_psd(&fixture_vo("corrupt.psd"))
        .unwrap_err();
    assert!(matches!(err, ScriptingError::PsdParse { .. }));
}

#[test]
fn unit_adapter_rejects_empty_psd_in_validate_and_reports_zero_layers_in_info() {
    let adapter = CapabilitiesPsdAdapter::new();
    let err = adapter.validate_psd(&fixture_vo("empty.psd")).unwrap_err();
    assert!(matches!(err, ScriptingError::PsdValidation { .. }));

    let info = adapter
        .get_psd_info(&fixture_vo("empty.psd"))
        .expect("empty.psd info");
    assert!(!info.has_layers);
    assert_eq!(info.layer_count, 0);
    assert_eq!(info.top_level_count, 0);
}

#[test]
fn unit_adapter_reads_real_fixtures_and_invalidates_cache_on_mtime_change() {
    let adapter = CapabilitiesPsdAdapter::new();

    let shirt_info = adapter
        .get_psd_info(&fixture_vo("fixture-simple.psd"))
        .expect("fixture-simple info");
    assert!(shirt_info.has_layers);
    assert_eq!(shirt_info.width, 1500);
    assert_eq!(shirt_info.height, 1500);
    assert_eq!(shirt_info.top_level_count, 3);
    assert_eq!(shirt_info.layer_count, 3);

    let first_layers = adapter
        .load_psd_for_input(&fixture_vo("fixture-simple.psd"))
        .expect("first load");
    let second_layers = adapter
        .load_psd_for_input(&fixture_vo("fixture-simple.psd"))
        .expect("cached load");
    assert_eq!(first_layers, second_layers);
    assert_eq!(first_layers.len(), 3);
    assert_eq!(first_layers[0].z_layer, ZLayer::Bottom);
    assert_eq!(first_layers[1].z_layer, ZLayer::Middle);
    assert_eq!(first_layers[2].z_layer, ZLayer::Topmost);

    // Verify cache invalidation when a file at the same path is overwritten with a newer mtime.
    let dir = tempfile::tempdir().expect("tempdir");
    let target = dir.path().join("mutable.psd");
    std::fs::copy(fixture_path("fixture-complex.psd"), &target).expect("copy complex");
    let target_vo = PsdFilePathVO::new(target.to_string_lossy().into_owned());
    assert_eq!(
        adapter
            .load_psd_for_input(&target_vo)
            .expect("load 1")
            .len(),
        19
    );

    std::thread::sleep(std::time::Duration::from_millis(20));
    std::fs::copy(fixture_path("fixture-simple.psd"), &target).expect("overwrite simple");
    assert_eq!(
        adapter
            .load_psd_for_input(&target_vo)
            .expect("load 2")
            .len(),
        3
    );
}

#[test]
fn unit_craft_psd_rgba8_hashes_are_deterministic_across_fixtures() {
    for name in ["fixture-simple.psd", "fixture-complex.psd"] {
        let bytes = std::fs::read(fixture_path(name)).expect("read fixture");
        let first_hashes = hash_fixture_rgba8(&bytes);
        let second_hashes = hash_fixture_rgba8(&bytes);
        assert!(
            !first_hashes.is_empty(),
            "fixture {name} should decode at least one RGBA8 layer"
        );
        assert_eq!(
            first_hashes, second_hashes,
            "RGBA8 decode hashes must be deterministic for {name}"
        );
    }
}

#[test]
fn unit_classifier_rules_cover_all_branches_and_direction_resolution() {
    let classifier = CapabilitiesLayerClassifier::new();

    // FX overrides z-order, even at Bottom.
    let fx = make_layer("[FX]1", ZLayer::Bottom, 100.0, 100.0, 0.0);
    let fx_res = classifier.classify_layer(&fx);
    assert_eq!(fx_res.category, "FX");
    assert_eq!(fx_res.reveal_style, RevealStyleVO::None);

    // Bottom non-FX is BACKGROUND.
    let bg = make_layer("mockup", ZLayer::Bottom, 500.0, 500.0, 0.0);
    let bg_res = classifier.classify_layer(&bg);
    assert_eq!(bg_res.category, "BACKGROUND");
    assert_eq!(bg_res.reveal_style, RevealStyleVO::None);

    // Semantic side vertical vs horizontal (both left and right).
    let side_v = make_layer("design left", ZLayer::Middle, 100.0, 250.0, 0.0);
    let side_v_res = classifier.classify_layer(&side_v);
    assert_eq!(side_v_res.reveal_style, RevealStyleVO::Brush);
    assert_eq!(side_v_res.motion, "vertical");
    assert_eq!(side_v_res.source_direction, SourceDirection::Top);

    let side_h_right = make_layer("design right", ZLayer::Middle, 300.0, 100.0, 0.0);
    let side_h_right_res = classifier.classify_layer(&side_h_right);
    assert_eq!(side_h_right_res.reveal_style, RevealStyleVO::Brush);
    assert_eq!(side_h_right_res.motion, "horizontal");
    assert_eq!(side_h_right_res.source_direction, SourceDirection::Right);

    let side_h_left = make_layer("design left", ZLayer::Middle, 300.0, 100.0, 0.0);
    let side_h_left_res = classifier.classify_layer(&side_h_left);
    assert_eq!(side_h_left_res.reveal_style, RevealStyleVO::Brush);
    assert_eq!(side_h_left_res.motion, "horizontal");
    assert_eq!(side_h_left_res.source_direction, SourceDirection::Left);

    // Zero/negative dimensions fall back to Drag.
    let zero_dim = make_layer("empty_art", ZLayer::Middle, 0.0, 100.0, 0.0);
    let zero_res = classifier.classify_layer(&zero_dim);
    assert_eq!(zero_res.reveal_style, RevealStyleVO::Drag);
    assert_eq!(zero_res.source_direction, SourceDirection::Top);

    // Elongated horizontal, diagonal (45° and 135°), vertical, diagonal-vertical fallback, and drag.
    let horiz = make_layer("rhinestone", ZLayer::Middle, 400.0, 100.0, 0.0);
    assert_eq!(classifier.classify_layer(&horiz).motion, "horizontal");

    let diag_45 = make_layer("stripe", ZLayer::Middle, 400.0, 100.0, 45.0);
    let diag_45_res = classifier.classify_layer(&diag_45);
    assert_eq!(diag_45_res.motion, "diagonal");
    assert_eq!(diag_45_res.source_direction, SourceDirection::BottomLeft);

    let diag_135 = make_layer("stripe", ZLayer::Middle, 400.0, 100.0, 135.0);
    let diag_135_res = classifier.classify_layer(&diag_135);
    assert_eq!(diag_135_res.motion, "diagonal");
    assert_eq!(diag_135_res.source_direction, SourceDirection::BottomRight);

    let vert = make_layer("column", ZLayer::Middle, 100.0, 300.0, 0.0);
    assert_eq!(classifier.classify_layer(&vert).motion, "vertical");
    assert_eq!(
        classifier.classify_layer(&vert).reveal_style,
        RevealStyleVO::Brush
    );

    // Vertical aspect_ratio <= 0.5 that is also diagonal falls through to Drag.
    let vert_diag = make_layer("slanted_column", ZLayer::Middle, 100.0, 300.0, 45.0);
    assert_eq!(
        classifier.classify_layer(&vert_diag).reveal_style,
        RevealStyleVO::Drag
    );

    let center = make_layer("design center", ZLayer::Middle, 500.0, 500.0, 0.0);
    let center_res = classifier.classify_layer(&center);
    assert_eq!(center_res.reveal_style, RevealStyleVO::Drag);
    assert_eq!(center_res.source_direction, SourceDirection::Bottom);

    let non_center = make_layer("logo", ZLayer::Middle, 500.0, 500.0, 0.0);
    let non_center_res = classifier.classify_layer(&non_center);
    assert_eq!(non_center_res.reveal_style, RevealStyleVO::Drag);
    assert_eq!(non_center_res.source_direction, SourceDirection::Top);

    // Direction resolution: previous == None defaults, alternation, and keyword overrides.
    let generic = make_layer("artwork", ZLayer::Middle, 200.0, 200.0, 0.0);
    assert_eq!(
        classifier.resolve_source_direction(&generic, MotionAxis::Horizontal, None),
        SourceDirection::Left
    );
    assert_eq!(
        classifier.resolve_source_direction(
            &generic,
            MotionAxis::Horizontal,
            Some(SourceDirection::Left)
        ),
        SourceDirection::Right
    );
    assert_eq!(
        classifier.resolve_source_direction(&generic, MotionAxis::Vertical, None),
        SourceDirection::Bottom
    );
    assert_eq!(
        classifier.resolve_source_direction(
            &generic,
            MotionAxis::Vertical,
            Some(SourceDirection::Bottom)
        ),
        SourceDirection::Top
    );
    assert_eq!(
        classifier.resolve_source_direction(&generic, MotionAxis::Diagonal, None),
        SourceDirection::BottomLeft
    );
    assert_eq!(
        classifier.resolve_source_direction(
            &generic,
            MotionAxis::Diagonal,
            Some(SourceDirection::BottomLeft)
        ),
        SourceDirection::BottomRight
    );

    // Keyword overrides ignore `previous`.
    let kw_right = make_layer("sleeve right", ZLayer::Middle, 200.0, 200.0, 0.0);
    assert_eq!(
        classifier.resolve_source_direction(
            &kw_right,
            MotionAxis::Horizontal,
            Some(SourceDirection::Right)
        ),
        SourceDirection::Right
    );
    let kw_left = make_layer("sleeve left", ZLayer::Middle, 200.0, 200.0, 0.0);
    assert_eq!(
        classifier.resolve_source_direction(
            &kw_left,
            MotionAxis::Horizontal,
            Some(SourceDirection::Left)
        ),
        SourceDirection::Left
    );
    let kw_bottom = make_layer("hem bottom", ZLayer::Middle, 200.0, 200.0, 0.0);
    assert_eq!(
        classifier.resolve_source_direction(
            &kw_bottom,
            MotionAxis::Vertical,
            Some(SourceDirection::Bottom)
        ),
        SourceDirection::Bottom
    );
    let kw_center = make_layer("crest center", ZLayer::Middle, 200.0, 200.0, 0.0);
    assert_eq!(
        classifier.resolve_source_direction(
            &kw_center,
            MotionAxis::Vertical,
            Some(SourceDirection::Bottom)
        ),
        SourceDirection::Bottom
    );
    let kw_top = make_layer("collar top", ZLayer::Middle, 200.0, 200.0, 0.0);
    assert_eq!(
        classifier.resolve_source_direction(
            &kw_top,
            MotionAxis::Vertical,
            Some(SourceDirection::Top)
        ),
        SourceDirection::Top
    );
}

#[test]
fn unit_timeline_calculator_durations() {
    let calc = CapabilitiesTimelineCalculator::new();
    assert_eq!(calc.calculate_duration(RevealStyleVO::None).seconds, 0.0);
    assert_eq!(
        calc.calculate_duration(RevealStyleVO::Brush).seconds,
        BRUSH_DURATION
    );
    assert_eq!(
        calc.calculate_duration(RevealStyleVO::Drag).seconds,
        DRAG_DURATION
    );
    assert_eq!(
        calc.calculate_clip_duration(RevealStyleVO::None).seconds,
        0.0
    );
    assert_eq!(
        calc.calculate_clip_duration(RevealStyleVO::Brush).seconds,
        CLIP_MASK_DURATION_SECONDS
    );
    assert_eq!(
        calc.calculate_clip_duration(RevealStyleVO::Drag).seconds,
        CLIP_MASK_DURATION_SECONDS
    );
}

#[test]
fn unit_timeline_speed_factor_scales_all_durations() {
    assert_eq!(TIMELINE_SPEED_FACTOR, 2.0);
    assert_eq!(BRUSH_DURATION, 2.5 / TIMELINE_SPEED_FACTOR);
    assert_eq!(DRAG_DURATION, 3.0 / TIMELINE_SPEED_FACTOR);
    assert_eq!(CLIP_MASK_DURATION_SECONDS, 0.5 / TIMELINE_SPEED_FACTOR);
    assert_eq!(HOLD_AFTER_REVEAL_SECONDS, 1.0 / TIMELINE_SPEED_FACTOR);
    assert_eq!(INTRO_DURATION, 0.2 / TIMELINE_SPEED_FACTOR);
    assert_eq!(INTRO_ZOOM_DURATION, 1.0 / TIMELINE_SPEED_FACTOR);
    assert_eq!(OUTRO_DURATION, 2.0 / TIMELINE_SPEED_FACTOR);
    // Scaled contract values at the default factor of 2.0.
    assert_eq!(BRUSH_DURATION, 1.25);
    assert_eq!(DRAG_DURATION, 1.5);
    assert_eq!(CLIP_MASK_DURATION_SECONDS, 0.25);
    assert_eq!(HOLD_AFTER_REVEAL_SECONDS, 0.5);
    assert_eq!(INTRO_DURATION, 0.1);
    assert_eq!(INTRO_ZOOM_DURATION, 0.5);
    assert_eq!(OUTRO_DURATION, 1.0);
}

#[test]
fn unit_geometry_utilities_and_motion_axis_parsing() {
    assert_eq!(
        psd_shared::sanitize_name("  layer\x00\x07 name \x7f "),
        "layer name"
    );
    assert_eq!(extract_bbox(None), (0, 0, 0, 0));
    assert_eq!(extract_bbox(Some((10, 20, 110, 220))), (10, 20, 100, 200));
    assert_eq!(extract_bbox(Some((100, 200, 50, 100))), (100, 200, 0, 0));

    // Raster budget boundaries: <= 0, exact limit (8000*8000 = 64_000_000), and limit + 1.
    assert!(!exceeds_raster_budget(0, 100));
    assert!(!exceeds_raster_budget(-10, 100));
    assert!(!exceeds_raster_budget(8_000, 8_000));
    assert!(exceeds_raster_budget(8_000, 8_001));
    assert!(exceeds_raster_budget(MAX_LAYER_RASTER_PIXELS, 2));
    assert_eq!(slugify_layer_id("Layer A/B"), "layer_a_b");

    // MotionAxis::from_str trims and is case-insensitive.
    assert_eq!(
        MotionAxis::from_str("  HORIZONTAL ").unwrap(),
        MotionAxis::Horizontal
    );
    assert_eq!(
        MotionAxis::from_str("Vertical").unwrap(),
        MotionAxis::Vertical
    );
    assert_eq!(
        MotionAxis::from_str("DIAGONAL\n").unwrap(),
        MotionAxis::Diagonal
    );
    assert!(MotionAxis::from_str("invalid").is_err());

    // Empty, all-zero, truncated, and single-pixel alpha buffers.
    assert_eq!(tight_content_bbox_from_alpha(0, 0, 0, 0, &[]), (0, 0, 0, 0));
    assert_eq!(
        tight_content_bbox_from_alpha(0, 0, 4, 4, &[0u8; 16]),
        (0, 0, 0, 0)
    );
    assert_eq!(
        tight_content_bbox_from_alpha(0, 0, 4, 4, &[255u8; 3]),
        (0, 0, 0, 0)
    );
    assert_eq!(oriented_extent_from_alpha(0, 0, &[]), (0.0, 0.0, 0.0));
    assert_eq!(
        oriented_extent_from_alpha(4, 4, &[255u8; 3]),
        (0.0, 0.0, 0.0)
    );
    let mut single_px = vec![0u8; 16];
    single_px[5] = 255;
    assert_eq!(
        oriented_extent_from_alpha(4, 4, &single_px),
        (0.0, 0.0, 0.0)
    );

    // Horizontal bar (b == 0, a >= c).
    let mut horiz = vec![0u8; 16];
    horiz[2 * 4 + 1] = 255;
    horiz[2 * 4 + 2] = 255;
    assert_eq!(
        tight_content_bbox_from_alpha(10, 20, 4, 4, &horiz),
        (11, 22, 2, 1)
    );
    let (major, minor, angle) = oriented_extent_from_alpha(4, 4, &horiz);
    assert!((major - 1.0).abs() < 1e-9);
    assert!(minor.abs() < 1e-9);
    assert!(angle.abs() < 1e-9 || (angle - 180.0).abs() < 1e-9);

    // Vertical bar (b == 0, a < c).
    let mut vert = vec![0u8; 16];
    vert[2] = 255;
    vert[4 + 2] = 255;
    vert[2 * 4 + 2] = 255;
    let (v_major, v_minor, v_angle) = oriented_extent_from_alpha(4, 4, &vert);
    assert!((v_major - 2.0).abs() < 1e-9);
    assert!(v_minor.abs() < 1e-9);
    assert!((v_angle - 90.0).abs() < 1e-9);

    // 45° diagonal cluster (b > 0, main eigendecomposition branch).
    let mut diag45 = vec![0u8; 25];
    for i in 0..5 {
        diag45[i * 5 + i] = 255;
    }
    let (d45_major, d45_minor, d45_angle) = oriented_extent_from_alpha(5, 5, &diag45);
    assert!((d45_major - 4.0 * std::f64::consts::SQRT_2).abs() < 1e-9);
    assert!(d45_minor.abs() < 1e-9);
    assert!((d45_angle - 45.0).abs() < 1e-9);

    // 135° diagonal cluster (b < 0).
    let mut diag135 = vec![0u8; 25];
    for i in 0..5 {
        diag135[i * 5 + (4 - i)] = 255;
    }
    let (d135_major, d135_minor, d135_angle) = oriented_extent_from_alpha(5, 5, &diag135);
    assert!((d135_major - 4.0 * std::f64::consts::SQRT_2).abs() < 1e-9);
    assert!(d135_minor.abs() < 1e-9);
    assert!((d135_angle - 135.0).abs() < 1e-9);

    // Steep diagonal (c > a with non-zero b) exercising the cancellation-free c > a eigenvector branch.
    let mut steep = vec![0u8; 10 * 10];
    steep[4] = 255;
    steep[3 * 10 + 5] = 255;
    steep[6 * 10 + 5] = 255;
    steep[9 * 10 + 6] = 255;
    let (s_major, s_minor, s_angle) = oriented_extent_from_alpha(10, 10, &steep);
    assert!(s_major > 8.0);
    assert!(s_minor < 1.0);
    assert!(s_angle > 70.0 && s_angle < 85.0, "steep angle={s_angle}");
}
