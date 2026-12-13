//! Acceptance tests verifying manifest JSON schema and fixture parity against Python `modules/scripting`.

use std::collections::BTreeSet;
use std::path::PathBuf;

use psd_scripting::{
    ScriptingAggregate, ScriptingContainer, ScriptingError, ScriptingManifest, ScriptingRequestVO,
};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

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
fn acceptance_sycan_pants_matches_python_manifest_parity() {
    let (manifest, raw) = run_fixture_raw("sycan-pants.psd");
    assert!(
        manifest
            .psd_path
            .as_deref()
            .is_some_and(|p| p.ends_with("sycan-pants.psd")),
        "expected psd_path ending in sycan-pants.psd, got {:?}",
        manifest.psd_path
    );
    assert_eq!(manifest.total_frames, 6);
    assert_eq!(manifest.fps, 30.0);
    assert_eq!(manifest.duration_seconds, 0.2);
    assert_eq!(manifest.layers.len(), 1);

    // Verify exact raw JSON key sets match Python's ScriptingManifest / LayerManifest schema.
    let raw_val: serde_json::Value = serde_json::from_str(&raw).expect("parse raw json");
    let top_keys: BTreeSet<&str> = raw_val
        .as_object()
        .expect("top-level json object")
        .keys()
        .map(String::as_str)
        .collect();
    let expected_top: BTreeSet<&str> = [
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
    assert_eq!(layer.id, "layer_0");
    assert_eq!(layer.name, "pants");
    assert_eq!(layer.bounds.x, 0.0);
    assert_eq!(layer.bounds.y, 0.0);
    assert_eq!(layer.bounds.width, 1500.0);
    assert_eq!(layer.bounds.height, 1500.0);
    assert!(layer.visible);
    assert_eq!(layer.sequence_folder, "layer_0/");
    assert_eq!(layer.animation_type, "none");
    assert_eq!(layer.motion, "");
    assert_eq!(layer.source_direction, "center");
    assert_eq!(layer.visible_range, (0, 6));
    assert_eq!(layer.duration, 0.2);
    assert_eq!(layer.clip_duration, 0.0);
    assert_eq!(layer.blend_mode, "normal");
    assert_eq!(layer.mask_texture_path, None);
}

#[test]
fn acceptance_sycan_front_shirt_matches_python_manifest_parity() {
    let (manifest, _) = run_fixture_raw("sycan-front-shirt.psd");
    assert!(
        manifest
            .psd_path
            .as_deref()
            .is_some_and(|p| p.ends_with("sycan-front-shirt.psd")),
        "unexpected psd_path: {:?}",
        manifest.psd_path
    );
    assert_eq!(manifest.total_frames, 561);
    assert_eq!(manifest.fps, 30.0);
    assert_eq!(manifest.duration_seconds, 18.7);
    assert_eq!(manifest.layers.len(), 5);

    let expected = [
        (
            "layer_1",
            "mockup only hoodie",
            (145.0, 80.0, 1254.0, 1298.0),
            "none",
            "",
            "center",
            (0, 561),
            18.7,
            0.0,
        ),
        (
            "layer_2",
            "design left",
            (160.0, 756.0, 130.0, 284.0),
            "brush",
            "vertical",
            "top",
            (36, 126),
            2.5,
            0.5,
        ),
        (
            "layer_3",
            "design right",
            (1244.0, 764.0, 145.0, 275.0),
            "brush",
            "vertical",
            "top",
            (156, 246),
            2.5,
            0.5,
        ),
        (
            "layer_4",
            "design center",
            (406.0, 482.0, 746.0, 674.0),
            "drag",
            "vertical",
            "bottom",
            (276, 381),
            3.0,
            0.5,
        ),
        (
            "layer_5",
            "rhinestone",
            (487.0, 631.0, 585.0, 119.0),
            "brush",
            "horizontal",
            "left",
            (411, 501),
            2.5,
            0.5,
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
        assert_eq!(actual.animation_type, exp.3);
        assert_eq!(actual.motion, exp.4);
        assert_eq!(actual.source_direction, exp.5);
        assert_eq!(actual.visible_range, exp.6);
        assert_eq!(actual.duration, exp.7);
        assert_eq!(actual.clip_duration, exp.8);
        assert_eq!(actual.blend_mode, "normal");
        assert!(actual.visible);
        assert_eq!(actual.mask_texture_path, None);
    }
}

#[test]
fn acceptance_fx_hoodie_matches_python_manifest_parity() {
    let (manifest, _) = run_fixture_raw("fx-hoodie.psd");
    assert!(
        manifest
            .psd_path
            .as_deref()
            .is_some_and(|p| p.ends_with("fx-hoodie.psd")),
        "unexpected psd_path: {:?}",
        manifest.psd_path
    );
    assert_eq!(manifest.total_frames, 1581);
    assert_eq!(manifest.fps, 30.0);
    assert_eq!(manifest.duration_seconds, 52.7);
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
            (5.0, 1.0, 92.0, 95.0),
            "none",
            "",
            "center",
            (0, 1581),
            52.7,
            0.0,
            "normal",
            None,
        ),
        (
            "layer_2",
            "Pally left",
            (6.0, 50.0, 12.0, 22.0),
            "brush",
            "vertical",
            "top",
            (36, 126),
            2.5,
            0.5,
            "normal",
            None,
        ),
        (
            "layer_3",
            "Pally right",
            (84.0, 50.0, 12.0, 22.0),
            "brush",
            "vertical",
            "top",
            (156, 246),
            2.5,
            0.5,
            "normal",
            None,
        ),
        (
            "layer_4",
            "pally hollywood",
            (53.0, 58.0, 20.0, 9.0),
            "brush",
            "horizontal",
            "left",
            (276, 366),
            2.5,
            0.5,
            "normal",
            None,
        ),
        (
            "layer_7",
            "DIVINE TRANSMISSION ACTIVE  • SPIRIT OVER FLESH • REDEMPTION.",
            (26.0, 58.0, 24.0, 16.0),
            "drag",
            "vertical",
            "top",
            (396, 501),
            3.0,
            0.5,
            "normal",
            None,
        ),
        (
            "layer_8",
            "FROM DUST WE CAME AND TO DUST WE SHALL RETURN, YET THROUGH THE",
            (25.0, 36.0, 25.0, 6.0),
            "brush",
            "horizontal",
            "left",
            (531, 621),
            2.5,
            0.5,
            "normal",
            None,
        ),
        (
            "layer_9",
            "HE CARRIED THE PAIN SO WE COULD FIND PEACE",
            (60.0, 65.0, 19.0, 6.0),
            "brush",
            "horizontal",
            "left",
            (651, 741),
            2.5,
            0.5,
            "normal",
            None,
        ),
        (
            "layer_10",
            "DIVINE OPERATING SYSTEM",
            (53.0, 35.0, 10.0, 6.0),
            "drag",
            "vertical",
            "top",
            (771, 876),
            3.0,
            0.5,
            "normal",
            None,
        ),
        (
            "layer_11",
            "salip",
            (28.0, 30.0, 46.0, 46.0),
            "drag",
            "vertical",
            "top",
            (906, 1011),
            3.0,
            0.5,
            "normal",
            None,
        ),
        (
            "layer_12",
            "xinn_Jesus_Christ_the_Merciful_Lord_Divine_Mercy_image_standi_1f4da6d3-1a41-48e3-80a7-3f8565c77d3c_0",
            (55.0, 30.0, 22.0, 42.0),
            "drag",
            "vertical",
            "top",
            (1041, 1146),
            3.0,
            0.5,
            "normal",
            None,
        ),
        (
            "layer_13",
            "nytwolf_a_rough_charcoal_sketch_of_Jesus_Christs_face_wearing_8e7ca0cb-4d10-4abf-b6d3-26ce5149e7b8_0",
            (24.0, 44.0, 28.0, 36.0),
            "drag",
            "vertical",
            "top",
            (1176, 1281),
            3.0,
            0.5,
            "normal",
            None,
        ),
        (
            "layer_1579",
            "rhinestone",
            (30.0, 41.0, 43.0, 10.0),
            "brush",
            "horizontal",
            "left",
            (1311, 1401),
            2.5,
            0.5,
            "normal",
            None,
        ),
        (
            "layer_1608",
            "blink",
            (30.0, 41.0, 43.0, 10.0),
            "brush",
            "horizontal",
            "left",
            (1431, 1521),
            2.5,
            0.5,
            "normal",
            None,
        ),
        (
            "layer_6",
            "[FX]6",
            (1.0, -2.0, 100.0, 105.0),
            "none",
            "",
            "center",
            (0, 1581),
            52.7,
            0.0,
            "overlay",
            None,
        ),
        (
            "layer_145",
            "[FX]5",
            (-3.0, -19.0, 109.0, 138.0),
            "none",
            "",
            "center",
            (0, 1581),
            52.7,
            0.0,
            "multiply",
            None,
        ),
        (
            "layer_155",
            "[FX]4",
            (-3.0, -19.0, 109.0, 138.0),
            "none",
            "",
            "center",
            (0, 1581),
            52.7,
            0.0,
            "color_burn",
            None,
        ),
        (
            "layer_144",
            "[FX]3",
            (-3.0, -19.0, 109.0, 138.0),
            "none",
            "",
            "center",
            (0, 1581),
            52.7,
            0.0,
            "multiply",
            None,
        ),
        (
            "layer_143",
            "[FX]2",
            (-3.0, -19.0, 109.0, 138.0),
            "none",
            "",
            "center",
            (0, 1581),
            52.7,
            0.0,
            "screen",
            None,
        ),
        (
            "layer_5",
            "[FX]1",
            (49.0, 27.0, 4.0, 6.0),
            "none",
            "",
            "center",
            (0, 1581),
            52.7,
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
        assert_eq!(actual.animation_type, exp.3, "anim type on {}", exp.1);
        assert_eq!(actual.motion, exp.4, "motion on {}", exp.1);
        assert_eq!(actual.source_direction, exp.5, "dir on {}", exp.1);
        assert_eq!(actual.visible_range, exp.6, "range on {}", exp.1);
        assert_eq!(actual.duration, exp.7, "duration on {}", exp.1);
        assert_eq!(actual.clip_duration, exp.8, "clip on {}", exp.1);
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
