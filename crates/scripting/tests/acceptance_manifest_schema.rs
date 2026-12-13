//! Acceptance tests verifying manifest JSON schema and fixture parity against Python `modules/scripting`.

use std::path::PathBuf;
use std::sync::Arc;

use psd_scripting::{
    CapabilitiesCraftPsdAdapter, CapabilitiesLayerClassifier, CapabilitiesScriptingManifestWriter,
    CapabilitiesTimelineCalculator, ILayerClassifierProtocol, IManifestWriterProtocol,
    IPsdInputProtocol, IScriptingProtocol, ITimelineCalculatorProtocol, ScriptingCapability,
    ScriptingError, ScriptingManifest, ScriptingOrchestrator,
};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

fn fixture_vo(name: &str) -> PsdFilePathVO {
    let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name);
    PsdFilePathVO::new(path.to_string_lossy().into_owned())
}

fn build_orchestrator() -> ScriptingOrchestrator {
    let psd_adapter: Arc<dyn IPsdInputProtocol> = Arc::new(CapabilitiesCraftPsdAdapter::new());
    let layer_classifier: Arc<dyn ILayerClassifierProtocol> =
        Arc::new(CapabilitiesLayerClassifier::new());
    let timeline_calculator: Arc<dyn ITimelineCalculatorProtocol> =
        Arc::new(CapabilitiesTimelineCalculator::new());
    let manifest_writer: Arc<dyn IManifestWriterProtocol> =
        Arc::new(CapabilitiesScriptingManifestWriter::new());
    let capability: Arc<dyn IScriptingProtocol> = Arc::new(ScriptingCapability::new(
        Arc::clone(&psd_adapter),
        layer_classifier,
        timeline_calculator,
        manifest_writer,
    ));
    ScriptingOrchestrator::new(psd_adapter, capability)
}

fn run_fixture(name: &str) -> ScriptingManifest {
    let orchestrator = build_orchestrator();
    let dir = tempfile::tempdir().expect("tempdir");
    let out = dir.path().join("scripting-manifest.json");
    let written = orchestrator
        .orchestrate(
            &fixture_vo(name),
            None,
            Some(&ManifestPathVO::new(out.to_string_lossy().into_owned())),
            None,
        )
        .expect("orchestrate fixture");
    let raw = std::fs::read_to_string(&written.value).expect("read manifest json");
    serde_json::from_str(&raw).expect("deserialize ScriptingManifest")
}

#[test]
fn acceptance_sycan_pants_matches_python_manifest_parity() {
    let manifest = run_fixture("sycan-pants.psd");
    assert_eq!(manifest.total_frames, 6);
    assert_eq!(manifest.fps, 30.0);
    assert_eq!(manifest.duration_seconds, 0.2);
    assert_eq!(manifest.layers.len(), 1);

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
    let manifest = run_fixture("sycan-front-shirt.psd");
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
    }
}

#[test]
fn acceptance_fx_hoodie_matches_python_manifest_parity() {
    let manifest = run_fixture("fx-hoodie.psd");
    assert_eq!(manifest.total_frames, 1581);
    assert_eq!(manifest.fps, 30.0);
    assert_eq!(manifest.duration_seconds, 52.7);
    assert_eq!(manifest.layers.len(), 19);

    // Base layer
    let base = &manifest.layers[0];
    assert_eq!(base.id, "layer_1");
    assert_eq!(base.name, "grunge copy 3");
    assert_eq!(base.animation_type, "none");
    assert_eq!(base.visible_range, (0, 1581));

    // FX layers at the top of the stack retain their exact blend modes and static timing.
    let fx_expected = [
        ("layer_6", "[FX]6", "overlay"),
        ("layer_145", "[FX]5", "multiply"),
        ("layer_155", "[FX]4", "color_burn"),
        ("layer_144", "[FX]3", "multiply"),
        ("layer_143", "[FX]2", "screen"),
        ("layer_5", "[FX]1", "normal"),
    ];
    let fx_slice = &manifest.layers[13..19];
    for (actual, (id, name, blend)) in fx_slice.iter().zip(fx_expected.iter()) {
        assert_eq!(actual.id, *id);
        assert_eq!(actual.name, *name);
        assert_eq!(actual.animation_type, "none");
        assert_eq!(actual.visible_range, (0, 1581));
        assert_eq!(actual.blend_mode, *blend);
    }
}

#[test]
fn acceptance_error_fixtures_match_python_error_categories() {
    let orchestrator = build_orchestrator();

    let empty_err = orchestrator
        .orchestrate(&fixture_vo("empty.psd"), None, None, None)
        .unwrap_err();
    assert!(matches!(empty_err, ScriptingError::PsdValidation { .. }));

    let corrupt_err = orchestrator
        .orchestrate(&fixture_vo("corrupt.psd"), None, None, None)
        .unwrap_err();
    assert!(matches!(corrupt_err, ScriptingError::PsdParse { .. }));
}
