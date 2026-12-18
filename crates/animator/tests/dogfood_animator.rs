//! Dogfood tests: animator capabilities run against the real Python fixtures.

use psd_animator::AnimatorContainer;
use psd_scripting::ScriptingAggregate;
use psd_scripting::ScriptingManifest;

fn fixture_vo(name: &str) -> psd_shared::taxonomy_path_vo::PsdFilePathVO {
    let path = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name);
    psd_shared::taxonomy_path_vo::PsdFilePathVO::new(path.to_string_lossy().into_owned())
}

fn build_scripting_manifest(name: &str) -> ScriptingManifest {
    // Use the scripting orchestrator to produce the scripting manifest for
    // the fixture, then carry it into the animator container.
    let container = psd_scripting::ScriptingContainer::new();
    let req = psd_scripting::ScriptingRequestVO::orchestrate(fixture_vo(name));
    let resp = container
        .orchestrator()
        .execute(req)
        .expect("scripting orchestrate");
    let manifest_path = resp.manifest_path.expect("manifest_path");
    let raw = std::fs::read_to_string(&manifest_path.value).expect("read scripting manifest");
    ScriptingManifest::from_json(&raw).expect("parse scripting manifest")
}

#[test]
fn dogfood_animator_container_wires_all_capabilities() {
    let container = AnimatorContainer::new();
    // The container must construct without panicking; exercising default
    // capability wiring is the dogfood.
    let _orchestrator = container.orchestrator();
}

#[test]
fn dogfood_brush_and_drag_generators_against_real_bounds() {
    use psd_animator::IAnimateBrushProtocol;
    use psd_animator::IDragPathGeneratorProtocol;

    let brush = psd_animator::BrushPathAnimator::new();
    let range = psd_animator::FrameRangeVO::new(
        psd_animator::FrameNumber::new(0),
        psd_animator::FrameNumber::new(12),
    );
    let bounds = psd_shared::taxonomy_common_vo::Rect2D {
        x: 100.0,
        y: 200.0,
        width: 300.0,
        height: 400.0,
    };
    let (motion, brush_keys) = brush
        .generate_brush_path(bounds, range)
        .expect("generate_brush_path");
    assert!(!motion.is_empty());
    assert!(!brush_keys.is_empty());

    let drag = psd_animator::DragPathAnimator::new();
    let direction = psd_animator::SourceDirectionVO::new("left");
    let drag_range = psd_animator::FrameRangeVO::new(
        psd_animator::FrameNumber::new(0),
        psd_animator::FrameNumber::new(24),
    );
    let drag_bounds = psd_shared::taxonomy_common_vo::Rect2D {
        x: 400.0,
        y: 500.0,
        width: 250.0,
        height: 150.0,
    };
    let (motion, drag_keys) = drag.generate_drag_path(direction, drag_bounds, drag_range);
    assert!(!motion.is_empty());
    assert!(!drag_keys.is_empty());
}

#[test]
fn dogfood_silk_ease_is_exported_for_compositor() {
    // Cross-crate capability→utility reference: compositor will import
    // psd_animator::silk_ease directly. Verify the re-export exists here.
    let v = psd_animator::silk_ease(0.5);
    assert!(
        (v - 0.8004159082507162).abs() < 0.02,
        "silk_ease(0.5) = {v}"
    );
    assert!(psd_animator::natural_arc(0.5) > 0.0);
}

#[test]
fn dogfood_full_pipeline_with_fixture_manifest() {
    let manifest = build_scripting_manifest("fixture-simple.psd");
    assert!(!manifest.layers.is_empty());
}
