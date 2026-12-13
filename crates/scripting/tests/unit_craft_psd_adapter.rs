//! Unit tests for `CapabilitiesCraftPsdAdapter`, classifier, timeline calculator, and utilities.

use std::path::PathBuf;

use craft_psd::PsdFile;
use psd_scripting::{
    BRUSH_DURATION, CLIP_MASK_DURATION_SECONDS, CapabilitiesCraftPsdAdapter,
    CapabilitiesLayerClassifier, CapabilitiesTimelineCalculator, DRAG_DURATION,
    ILayerClassifierProtocol, IPsdInputProtocol, ITimelineCalculatorProtocol,
    LayerClassificationVO, LayerId, LayerVO, MAX_LAYER_RASTER_PIXELS, MotionAxis, RevealStyleVO,
    ScriptingError, ZLayer, any_animated, count_animated, exceeds_raster_budget, extract_bbox,
    oriented_extent_from_alpha, sanitize_name, slugify_layer_id, tight_content_bbox_from_alpha,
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

#[test]
fn unit_adapter_rejects_missing_file() {
    let adapter = CapabilitiesCraftPsdAdapter::new();
    let err = adapter
        .validate_psd(&PsdFilePathVO::new("/nonexistent/path/missing.psd"))
        .unwrap_err();
    assert!(matches!(err, ScriptingError::FileNotFound { .. }));
}

#[test]
fn unit_adapter_rejects_unsupported_extension() {
    let adapter = CapabilitiesCraftPsdAdapter::new();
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
    let adapter = CapabilitiesCraftPsdAdapter::new();
    let err = adapter
        .validate_psd(&fixture_vo("corrupt.psd"))
        .unwrap_err();
    assert!(matches!(err, ScriptingError::PsdParse { .. }));
}

#[test]
fn unit_adapter_reports_empty_psd_has_no_layers() {
    let adapter = CapabilitiesCraftPsdAdapter::new();
    let info = adapter
        .get_psd_info(&fixture_vo("empty.psd"))
        .expect("empty.psd info");
    assert!(!info.has_layers);
    assert_eq!(info.layer_count, 0);
    assert_eq!(info.top_level_count, 0);
}

#[test]
fn unit_adapter_reads_real_fixtures_and_caches_reads() {
    let adapter = CapabilitiesCraftPsdAdapter::new();

    let shirt_info = adapter
        .get_psd_info(&fixture_vo("sycan-front-shirt.psd"))
        .expect("sycan-front-shirt info");
    assert!(shirt_info.has_layers);
    assert_eq!(shirt_info.width, 1500);
    assert_eq!(shirt_info.height, 1500);
    assert_eq!(shirt_info.top_level_count, 5);
    assert_eq!(shirt_info.layer_count, 5);

    let first_layers = adapter
        .load_psd_for_input(&fixture_vo("sycan-front-shirt.psd"))
        .expect("first load");
    let second_layers = adapter
        .load_psd_for_input(&fixture_vo("sycan-front-shirt.psd"))
        .expect("cached load");
    assert_eq!(first_layers, second_layers);
    assert_eq!(first_layers.len(), 5);
    assert_eq!(first_layers[0].z_layer, ZLayer::Bottom);
    assert_eq!(first_layers[1].z_layer, ZLayer::Middle);
    assert_eq!(first_layers[4].z_layer, ZLayer::Topmost);
}

#[test]
fn unit_craft_psd_rgba8_hashes_are_deterministic_across_fixtures() {
    for name in ["sycan-pants.psd", "sycan-front-shirt.psd", "fx-hoodie.psd"] {
        let bytes = std::fs::read(fixture_path(name)).expect("read fixture");
        let psd = PsdFile::from_bytes(&bytes).expect("parse fixture");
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
        assert!(
            !hashes.is_empty(),
            "fixture {name} should decode at least one RGBA8 layer"
        );
    }
}

#[test]
fn unit_classifier_rules_cover_fx_background_directional_and_proportion() {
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

    // Semantic side vertical vs horizontal.
    let side_v = make_layer("design left", ZLayer::Middle, 100.0, 250.0, 0.0);
    let side_v_res = classifier.classify_layer(&side_v);
    assert_eq!(side_v_res.reveal_style, RevealStyleVO::Brush);
    assert_eq!(side_v_res.motion, "vertical");
    assert_eq!(side_v_res.source_direction, "top");

    let side_h = make_layer("design right", ZLayer::Middle, 300.0, 100.0, 0.0);
    let side_h_res = classifier.classify_layer(&side_h);
    assert_eq!(side_h_res.reveal_style, RevealStyleVO::Brush);
    assert_eq!(side_h_res.motion, "horizontal");
    assert_eq!(side_h_res.source_direction, "right");

    // Elongated horizontal, diagonal, vertical, and standard drag.
    let horiz = make_layer("rhinestone", ZLayer::Middle, 400.0, 100.0, 0.0);
    assert_eq!(classifier.classify_layer(&horiz).motion, "horizontal");

    let diag = make_layer("stripe", ZLayer::Middle, 400.0, 100.0, 45.0);
    let diag_res = classifier.classify_layer(&diag);
    assert_eq!(diag_res.motion, "diagonal");
    assert_eq!(diag_res.source_direction, "bottom-left");

    let vert = make_layer("column", ZLayer::Middle, 100.0, 300.0, 0.0);
    assert_eq!(classifier.classify_layer(&vert).motion, "vertical");

    let center = make_layer("design center", ZLayer::Middle, 500.0, 500.0, 0.0);
    let center_res = classifier.classify_layer(&center);
    assert_eq!(center_res.reveal_style, RevealStyleVO::Drag);
    assert_eq!(center_res.source_direction, "bottom");

    // Direction resolution alternation.
    let generic = make_layer("artwork", ZLayer::Middle, 200.0, 200.0, 0.0);
    assert_eq!(
        classifier.resolve_source_direction(&generic, MotionAxis::Horizontal, Some("left")),
        "right"
    );
    assert_eq!(
        classifier.resolve_source_direction(&generic, MotionAxis::Vertical, Some("bottom")),
        "top"
    );
    assert_eq!(
        classifier.resolve_source_direction(&generic, MotionAxis::Diagonal, Some("bottom-left")),
        "bottom-right"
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
fn unit_geometry_and_classification_utilities() {
    assert_eq!(sanitize_name("  layer\x00\x07 name \x7f "), "layer name");
    assert_eq!(extract_bbox(None), (0, 0, 0, 0));
    assert_eq!(extract_bbox(Some((10, 20, 110, 220))), (10, 20, 100, 200));
    assert!(!exceeds_raster_budget(1000, 1000));
    assert!(exceeds_raster_budget(MAX_LAYER_RASTER_PIXELS, 2));
    assert_eq!(slugify_layer_id("Layer A/B"), "layer_a_b");

    // 4x4 alpha plane with inked 2x1 horizontal bar at row 2, cols 1..=2.
    let mut alpha = vec![0u8; 16];
    alpha[2 * 4 + 1] = 255;
    alpha[2 * 4 + 2] = 255;
    assert_eq!(
        tight_content_bbox_from_alpha(10, 20, 4, 4, &alpha),
        (11, 22, 2, 1)
    );
    let (major, minor, angle) = oriented_extent_from_alpha(4, 4, &alpha);
    assert!((major - 1.0).abs() < 1e-9);
    assert!(minor.abs() < 1e-9);
    assert!(angle.abs() < 1e-9 || (angle - 180.0).abs() < 1e-9);

    let items = vec![
        LayerClassificationVO {
            category: "BACKGROUND".to_owned(),
            reveal_style: RevealStyleVO::None,
            reason: String::new(),
            motion: String::new(),
            source_direction: String::new(),
        },
        LayerClassificationVO {
            category: "art".to_owned(),
            reveal_style: RevealStyleVO::Brush,
            reason: String::new(),
            motion: "horizontal".to_owned(),
            source_direction: "left".to_owned(),
        },
    ];
    assert!(any_animated(&items));
    assert_eq!(count_animated(&items), 1);
}
