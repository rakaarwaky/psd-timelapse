//! Dogfood tests: animator capabilities run against the real Python fixtures.

use psd_animator::{
    AnimatorAggregate, AnimatorContainer, AnimatorManifestVO, AnimatorOperationVO,
    AnimatorRequestVO,
};
use psd_scripting::{ScriptingAggregate, ScriptingManifest};
use psd_shared::taxonomy_common_vo::{FilePath, Rect2D};

fn fixture_vo(name: &str) -> psd_shared::taxonomy_path_vo::PsdFilePathVO {
    let path = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name);
    psd_shared::taxonomy_path_vo::PsdFilePathVO::new(path.to_string_lossy().into_owned())
}

fn build_scripting_manifest(name: &str) -> ScriptingManifest {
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

fn make_synthetic_manifest() -> ScriptingManifest {
    ScriptingManifest {
        psd_path: Some("dogfood-synthetic.psd".to_owned()),
        total_frames: 60,
        fps: 30.0,
        duration_seconds: 2.0,
        layers: vec![
            psd_scripting::LayerManifest {
                id: "brush-0".to_owned(),
                name: "Brush Layer".to_owned(),
                bounds: Rect2D {
                    x: 100.0,
                    y: 100.0,
                    width: 200.0,
                    height: 120.0,
                },
                visible: true,
                sequence_folder: "brush-0/".to_owned(),
                animation_type: "brush".to_owned(),
                motion: "left-to-right".to_owned(),
                source_direction: "left".to_owned(),
                visible_range: (10, 40),
                duration: 1.0,
                clip_duration: 0.0,
                blend_mode: "normal".to_owned(),
                mask_texture_path: None,
            },
            psd_scripting::LayerManifest {
                id: "drag-1".to_owned(),
                name: "Drag Layer".to_owned(),
                bounds: Rect2D {
                    x: 300.0,
                    y: 200.0,
                    width: 180.0,
                    height: 140.0,
                },
                visible: true,
                sequence_folder: "drag-1/".to_owned(),
                animation_type: "drag".to_owned(),
                motion: "horizontal".to_owned(),
                source_direction: "right".to_owned(),
                visible_range: (20, 50),
                duration: 1.0,
                clip_duration: 0.0,
                blend_mode: "normal".to_owned(),
                mask_texture_path: None,
            },
        ],
    }
}

#[test]
fn dogfood_animator_container_wires_all_capabilities() {
    let container = AnimatorContainer::new();
    let manifest = make_synthetic_manifest();

    let request = AnimatorRequestVO::new(AnimatorOperationVO::CalculateTimeline)
        .with_scripting_manifest(manifest.clone());
    let response = container
        .orchestrator()
        .execute(request)
        .expect("default wired orchestrator must execute CalculateTimeline");
    let animated = response
        .animator_manifest
        .expect("animator_manifest must be present");
    assert_eq!(animated.total_frames, 60);
    assert_eq!(animated.layers.len(), 2);
    let brush_layer = animated.layers.get("brush-0").expect("brush-0 layer");
    assert!(!brush_layer.brush_keyframes.is_empty());
    assert!(!brush_layer.motion_keyframes.is_empty());
    let drag_layer = animated.layers.get("drag-1").expect("drag-1 layer");
    assert!(!drag_layer.drag_keyframes.is_empty());
    assert!(!drag_layer.motion_keyframes.is_empty());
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
    let scripting_manifest = build_scripting_manifest("sycan-pants.psd");
    assert!(!scripting_manifest.layers.is_empty());

    let dir = tempfile::tempdir().expect("tempdir");
    let out_file = dir.path().join("sycan-pants-animator.json");

    let request = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(FilePath::new(
            // Write a scripting manifest for the orchestrator to read
            dir.path()
                .join("scripting-manifest.json")
                .to_string_lossy()
                .into_owned(),
        ))
        .with_output_path(FilePath::new(out_file.to_string_lossy().into_owned()));
    // Pre-write the scripting manifest
    let scripting_json = scripting_manifest
        .to_json()
        .expect("serialize scripting manifest");
    std::fs::write(dir.path().join("scripting-manifest.json"), scripting_json)
        .expect("write scripting manifest");

    let response = AnimatorContainer::new()
        .orchestrator()
        .execute(request)
        .expect("animator orchestrate on sycan-pants.psd");

    // Orchestrate returns the written manifest path; read it to verify content.
    let written_path = response.manifest_path.expect("manifest_path");
    let raw = std::fs::read_to_string(&written_path.value).expect("read written animator manifest");
    let animated = AnimatorManifestVO::from_json(&raw).expect("parse written animator manifest");

    assert_eq!(animated.total_frames, scripting_manifest.total_frames);
    assert_eq!(animated.layers.len(), scripting_manifest.layers.len());
    // The fixture layers are classified as "none" animation type (static
    // composite layers), so no keyframes are generated — only total_frames
    // and layer count preservation are verified.
    let has_static = animated
        .layers
        .values()
        .any(|layer| layer.animation_type == "none");
    let has_keyframes = animated.layers.values().any(|layer| {
        !layer.motion_keyframes.is_empty()
            || !layer.brush_keyframes.is_empty()
            || !layer.drag_keyframes.is_empty()
    });
    assert!(
        has_static || has_keyframes,
        "sycan-pants.psd animator manifest must contain either static (none) layers or keyframed layers"
    );
}
