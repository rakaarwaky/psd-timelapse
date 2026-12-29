//! Acceptance tests verifying manifest JSON schema and fixture values against the
//! scaled golden baseline (Python baseline divided by `TIMELINE_SPEED_FACTOR`).

use std::collections::BTreeSet;
use std::path::PathBuf;

use psd_scripting::{
    ScriptingAggregate, ScriptingContainer, ScriptingError, ScriptingManifest, ScriptingRequestVO,
};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

fn approx(actual: f64, expected: f64) -> bool {
    (actual - expected).abs() < 1e-9
}

fn fixture_vo(name: &str) -> PsdFilePathVO {
    let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name);
    PsdFilePathVO::new(path.to_string_lossy().into_owned())
}

fn run_fixture_raw(name: &str) -> (ScriptingManifest, String) {
    let container = ScriptingContainer::new();
    let dir = tempfile::tempdir().expect("tempdir");
    let out = dir.path().join("scripting-manifest.json");
    let req = ScriptingRequestVO::orchestrate(fixture_vo(name))
        .with_output_path(ManifestPathVO::new(out.to_string_lossy().into_owned()));
    let resp = container
        .orchestrator()
        .execute(req)
        .expect("orchestrate fixture");
    let written = resp.manifest_path.expect("manifest_path");
    let raw = std::fs::read_to_string(&written.value).expect("read manifest json");
    let manifest = ScriptingManifest::from_json(&raw).expect("deserialize ScriptingManifest");
    (manifest, raw)
}

#[test]
fn acceptance_fixture_simple_matches_scaled_manifest_baseline() {
    let (manifest, raw) = run_fixture_raw("fixture-simple.psd");
    assert!(
        manifest
            .psd_path
            .as_deref()
            .is_some_and(|p| p.ends_with("fixture-simple.psd")),
        "expected psd_path ending in fixture-simple.psd, got {:?}",
        manifest.psd_path
    );
    assert_eq!(manifest.total_frames, 176);
    assert_eq!(manifest.fps, 30.0);
    assert!(approx(manifest.duration_seconds, 5.85));
    assert_eq!(manifest.layers.len(), 3);

    // Verify exact raw JSON key sets match Python's ScriptingManifest / LayerManifest schema.
    let raw_val: serde_json::Value = serde_json::from_str(&raw).expect("parse raw json");
    let top_keys: BTreeSet<&str> = raw_val
        .as_object()
        .expect("top-level json object")
        .keys()
        .map(String::as_str)
        .collect();
    let expected_top: BTreeSet<&str> = [
        "canvas",
        "duration_seconds",
        "fps",
        "layers",
        "psd_path",
        "total_frames",
    ]
    .into_iter()
    .collect();
    assert_eq!(top_keys, expected_top);

    let layer_keys: BTreeSet<&str> = raw_val["layers"][0]
        .as_object()
        .expect("layer json object")
        .keys()
        .map(String::as_str)
        .collect();
    let expected_layer: BTreeSet<&str> = [
        "animation_type",
        "blend_mode",
        "bounds",
        "clip_duration",
        "duration",
        "id",
        "mask_texture_path",
        "motion",
        "name",
        "sequence_folder",
        "source_direction",
        "visible",
        "visible_range",
    ]
    .into_iter()
    .collect();
    assert_eq!(layer_keys, expected_layer);

    let layer = &manifest.layers[0];
    assert_eq!(layer.id, "layer_1");
    assert_eq!(layer.name, "Layer 1");
    assert_eq!(layer.bounds.x, 320.0);
    assert_eq!(layer.bounds.y, 111.0);
    assert_eq!(layer.bounds.width, 775.0);
    assert_eq!(layer.bounds.height, 1356.0);
    assert!(layer.visible);
    assert_eq!(layer.sequence_folder, "layer_1/");
    assert_eq!(layer.animation_type.as_str(), "none");
    assert_eq!(layer.motion, "");
    assert_eq!(layer.source_direction, "center");
    assert_eq!(layer.visible_range, (0, 176));
    assert!(approx(layer.duration, 5.85));
    assert!(approx(layer.clip_duration, 0.0));
    assert_eq!(layer.blend_mode, "normal");
    assert_eq!(layer.mask_texture_path, None);
}

#[test]
fn acceptance_fixture_simple_layers_match_scaled_manifest_baseline() {
    let (manifest, _) = run_fixture_raw("fixture-simple.psd");
    assert!(
        manifest
            .psd_path
            .as_deref()
            .is_some_and(|p| p.ends_with("fixture-simple.psd")),
        "unexpected psd_path: {:?}",
        manifest.psd_path
    );
    assert_eq!(manifest.total_frames, 176);
    assert_eq!(manifest.fps, 30.0);
    assert!(approx(manifest.duration_seconds, 5.85));
    assert_eq!(manifest.layers.len(), 3);

    let expected = [
        (
            "layer_1",
            "Layer 1",
            (320.0, 111.0, 775.0, 1356.0),
            "none",
            "",
            "center",
            (0, 176),
            5.85,
            0.0,
        ),
        (
            "layer_2",
            "Layer 2",
            (390.0, 516.0, 223.0, 663.0),
            "brush",
            "vertical",
            "bottom",
            (18, 63),
            1.25,
            0.25,
        ),
        (
            "layer_3",
            "Layer 3",
            (818.0, 242.0, 128.0, 126.0),
            "drag",
            "vertical",
            "top",
            (78, 130),
            1.5,
            0.25,
        ),
    ];

    for (actual, exp) in manifest.layers.iter().zip(expected.iter()) {
        assert_eq!(actual.id, exp.0);
        assert_eq!(actual.name, exp.1);
        assert_eq!(
            (
                actual.bounds.x,
                actual.bounds.y,
                actual.bounds.width,
                actual.bounds.height
            ),
            exp.2,
            "bounds mismatch on {}",
            exp.1
        );
        assert_eq!(actual.animation_type.as_str(), exp.3);
        assert_eq!(actual.motion, exp.4);
        assert_eq!(actual.source_direction, exp.5);
        assert_eq!(actual.visible_range, exp.6);
        assert!(approx(actual.duration, exp.7), "duration on {}", exp.1);
        assert!(approx(actual.clip_duration, exp.8), "clip on {}", exp.1);
        assert_eq!(actual.blend_mode, "normal");
        assert!(actual.visible);
        assert_eq!(actual.mask_texture_path, None);
    }
}

#[test]
fn acceptance_fixture_complex_matches_scaled_manifest_baseline() {
    let (manifest, _) = run_fixture_raw("fixture-complex.psd");
    assert!(
        manifest
            .psd_path
            .as_deref()
            .is_some_and(|p| p.ends_with("fixture-complex.psd")),
        "unexpected psd_path: {:?}",
        manifest.psd_path
    );
    assert_eq!(manifest.total_frames, 806);
    assert_eq!(manifest.fps, 30.0);
    assert!(approx(manifest.duration_seconds, 26.85));
    assert_eq!(manifest.layers.len(), 19);

    #[allow(clippy::type_complexity)]
    let expected: [(
        &str,
        &str,
        (f64, f64, f64, f64),
        &str,
        &str,
        &str,
        (u64, u64),
        f64,
        f64,
        &str,
        Option<&str>,
    ); 19] = [
        (
            "layer_1",
            "grunge copy 3",
            (50.0, 10.0, 920.0, 950.0),
            "none",
            "",
            "center",
            (0, 806),
            26.85,
            0.0,
            "normal",
            None,
        ),
        (
            "layer_2",
            "Pally left",
            (60.0, 500.0, 120.0, 220.0),
            "brush",
            "vertical",
            "bottom",
            (18, 63),
            1.25,
            0.25,
            "normal",
            None,
        ),
        (
            "layer_3",
            "Pally right",
            (840.0, 500.0, 120.0, 220.0),
            "brush",
            "vertical",
            "top",
            (78, 123),
            1.25,
            0.25,
            "normal",
            None,
        ),
        (
            "layer_4",
            "pally hollywood",
            (530.0, 580.0, 200.0, 90.0),
            "brush",
            "horizontal",
            "left",
            (138, 183),
            1.25,
            0.25,
            "normal",
            None,
        ),
        (
            "layer_7",
            "DIVINE TRANSMISSION ACTIVE  • SPIRIT OVER FLESH • REDEMPTION.",
            (260.0, 580.0, 237.0, 160.0),
            "drag",
            "vertical",
            "bottom",
            (198, 250),
            1.5,
            0.25,
            "normal",
            None,
        ),
        (
            "layer_8",
            "FROM DUST WE CAME AND TO DUST WE SHALL RETURN, YET THROUGH THE",
            (250.0, 363.0, 247.0, 54.0),
            "brush",
            "horizontal",
            "right",
            (266, 310),
            1.25,
            0.25,
            "normal",
            None,
        ),
        (
            "layer_9",
            "HE CARRIED THE PAIN SO WE COULD FIND PEACE",
            (600.0, 650.0, 186.0, 57.0),
            "brush",
            "horizontal",
            "left",
            (326, 370),
            1.25,
            0.25,
            "normal",
            None,
        ),
        (
            "layer_10",
            "DIVINE OPERATING SYSTEM",
            (530.0, 350.0, 100.0, 60.0),
            "drag",
            "vertical",
            "top",
            (386, 438),
            1.5,
            0.25,
            "normal",
            None,
        ),
        (
            "layer_11",
            "salip",
            (281.0, 300.0, 457.0, 460.0),
            "drag",
            "vertical",
            "bottom",
            (453, 506),
            1.5,
            0.25,
            "normal",
            None,
        ),
        (
            "layer_12",
            "xinn_Jesus_Christ_the_Merciful_Lord_Divine_Mercy_image_standi_1f4da6d3-1a41-48e3-80a7-3f8565c77d3c_0",
            (550.0, 300.0, 220.0, 420.0),
            "drag",
            "vertical",
            "top",
            (520, 573),
            1.5,
            0.25,
            "normal",
            None,
        ),
        (
            "layer_13",
            "nytwolf_a_rough_charcoal_sketch_of_Jesus_Christs_face_wearing_8e7ca0cb-4d10-4abf-b6d3-26ce5149e7b8_0",
            (240.0, 440.0, 280.0, 360.0),
            "drag",
            "vertical",
            "bottom",
            (588, 640),
            1.5,
            0.25,
            "normal",
            None,
        ),
        (
            "layer_1579",
            "rhinestone",
            (300.0, 410.0, 426.0, 100.0),
            "brush",
            "horizontal",
            "right",
            (656, 700),
            1.25,
            0.25,
            "normal",
            None,
        ),
        (
            "layer_1608",
            "blink",
            (303.0, 410.0, 423.0, 100.0),
            "brush",
            "horizontal",
            "left",
            (716, 760),
            1.25,
            0.25,
            "normal",
            None,
        ),
        (
            "layer_6",
            "[FX]6",
            (50.0, 10.0, 920.0, 950.0),
            "none",
            "",
            "center",
            (0, 806),
            26.85,
            0.0,
            "overlay",
            None,
        ),
        (
            "layer_145",
            "[FX]5",
            (50.0, 10.0, 920.0, 950.0),
            "none",
            "",
            "center",
            (0, 806),
            26.85,
            0.0,
            "multiply",
            None,
        ),
        (
            "layer_155",
            "[FX]4",
            (50.0, 10.0, 920.0, 950.0),
            "none",
            "",
            "center",
            (0, 806),
            26.85,
            0.0,
            "color_burn",
            None,
        ),
        (
            "layer_144",
            "[FX]3",
            (50.0, 10.0, 915.0, 950.0),
            "none",
            "",
            "center",
            (0, 806),
            26.85,
            0.0,
            "multiply",
            None,
        ),
        (
            "layer_143",
            "[FX]2",
            (50.0, 10.0, 920.0, 950.0),
            "none",
            "",
            "center",
            (0, 806),
            26.85,
            0.0,
            "screen",
            None,
        ),
        (
            "layer_5",
            "[FX]1",
            (494.0, 270.0, 36.0, 57.0),
            "none",
            "",
            "center",
            (0, 806),
            26.85,
            0.0,
            "normal",
            None,
        ),
    ];

    for (actual, exp) in manifest.layers.iter().zip(expected.iter()) {
        assert_eq!(actual.id, exp.0);
        assert_eq!(actual.name, exp.1);
        assert_eq!(
            (
                actual.bounds.x,
                actual.bounds.y,
                actual.bounds.width,
                actual.bounds.height
            ),
            exp.2,
            "bounds mismatch on {}",
            exp.1
        );
        assert!(actual.visible, "expected visible=true on {}", exp.1);
        assert_eq!(
            actual.animation_type.as_str(),
            exp.3,
            "anim type on {}",
            exp.1
        );
        assert_eq!(actual.motion, exp.4, "motion on {}", exp.1);
        assert_eq!(actual.source_direction, exp.5, "dir on {}", exp.1);
        assert_eq!(actual.visible_range, exp.6, "range on {}", exp.1);
        assert!(approx(actual.duration, exp.7), "duration on {}", exp.1);
        assert!(approx(actual.clip_duration, exp.8), "clip on {}", exp.1);
        assert_eq!(actual.blend_mode, exp.9, "blend on {}", exp.1);
        assert_eq!(
            actual.mask_texture_path.as_deref(),
            exp.10,
            "mask on {}",
            exp.1
        );
    }
}

#[test]
fn acceptance_error_fixtures_match_python_error_categories() {
    let container = ScriptingContainer::new();

    let empty_err = container
        .orchestrator()
        .execute(ScriptingRequestVO::orchestrate(fixture_vo("empty.psd")))
        .unwrap_err();
    assert!(matches!(empty_err, ScriptingError::PsdValidation { .. }));

    let corrupt_err = container
        .orchestrator()
        .execute(ScriptingRequestVO::orchestrate(fixture_vo("corrupt.psd")))
        .unwrap_err();
    assert!(matches!(corrupt_err, ScriptingError::PsdParse { .. }));
}
