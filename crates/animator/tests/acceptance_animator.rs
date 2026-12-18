//! Acceptance tests verifying animator manifest JSON schema against Python `modules/animator`.

use std::collections::BTreeSet;
use std::path::Path;

use psd_animator::{
    AnimatorAggregate, AnimatorContainer, AnimatorOperationVO, AnimatorRequestVO,
    AnimatorResponseVO,
};
use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;

fn write_scripting_manifest(dir: &Path, manifest: &ScriptingManifest) -> FilePath {
    let json = manifest.to_json().expect("serialize scripting manifest");
    let out = dir.join("scripting-manifest.json");
    std::fs::write(&out, json).expect("write scripting manifest");
    FilePath::from(out)
}

fn make_scripting_manifest() -> ScriptingManifest {
    ScriptingManifest {
        psd_path: Some("fx-hoodie.psd".to_owned()),
        total_frames: 6,
        fps: 30.0,
        duration_seconds: 0.2,
        layers: vec![psd_scripting::LayerManifest {
            id: "layer_0".to_owned(),
            name: "hoodie".to_owned(),
            bounds: psd_shared::taxonomy_common_vo::Rect2D {
                x: 0.0,
                y: 0.0,
                width: 1500.0,
                height: 1500.0,
            },
            visible: true,
            sequence_folder: "layer_0/".to_owned(),
            animation_type: "brush".to_owned(),
            motion: "left-to-right".to_owned(),
            source_direction: "top".to_owned(),
            visible_range: (0, 6),
            duration: 0.2,
            clip_duration: 0.0,
            blend_mode: "normal".to_owned(),
            mask_texture_path: None,
        }],
    }
}

fn run_animator_manifest(
    dir: &std::path::Path,
    manifest: &ScriptingManifest,
) -> (psd_animator::AnimatorManifestVO, String) {
    let container = AnimatorContainer::new();
    let orchestrate_path = write_scripting_manifest(dir, manifest);
    let out = dir.join("animator-manifest.json");
    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(orchestrate_path.clone())
        .with_output_path(FilePath::from(out.clone()));
    let resp = container.orchestrator().execute(req).expect("orchestrate");
    let written = resp.manifest_path.expect("manifest_path");
    let raw = std::fs::read_to_string(&written.value).expect("read animator manifest");
    let animator =
        psd_animator::AnimatorManifestVO::from_json(&raw).expect("deserialize animator manifest");
    (animator, raw)
}

#[test]
fn acceptance_fx_hoodie_animator_manifest_matches_python_schema() {
    let dir = tempfile::tempdir().expect("tempdir");
    let manifest = make_scripting_manifest();
    let (animator, raw) = run_animator_manifest(dir.path(), &manifest);

    let raw_val: serde_json::Value = serde_json::from_str(&raw).expect("parse raw json");
    let top_keys: BTreeSet<&str> = raw_val
        .as_object()
        .expect("top-level object")
        .keys()
        .map(String::as_str)
        .collect();
    let expected_top: BTreeSet<&str> = ["fps", "layers", "total_frames", "duration_seconds"]
        .into_iter()
        .collect();
    assert_eq!(top_keys, expected_top);

    let layer_val = raw_val["layers"].as_object().expect("layers object");
    let layer_keys: BTreeSet<&str> = layer_val
        .values()
        .next()
        .expect("one layer")
        .as_object()
        .expect("layer obj")
        .keys()
        .map(String::as_str)
        .collect();
    let expected_layer: BTreeSet<&str> = [
        "animation_type",
        "bounds",
        "brush_keyframes",
        "drag_keyframes",
        "frame_range",
        "layer_id",
        "motion_keyframes",
        "name",
        "source_direction",
        "visible",
    ]
    .into_iter()
    .collect();
    assert_eq!(layer_keys, expected_layer);

    assert_eq!(animator.total_frames, 6);
    assert_eq!(animator.fps, 30.0);
}

#[test]
fn acceptance_brush_keyframes_present_for_brush_layer() {
    let dir = tempfile::tempdir().expect("tempdir");
    let manifest = make_scripting_manifest();
    let (animator, _) = run_animator_manifest(dir.path(), &manifest);
    let layer = animator.layers.get("layer_0").expect("layer_0");
    assert!(!layer.brush_keyframes.is_empty());
    assert!(layer.motion_keyframes.len() >= layer.brush_keyframes.len());
    assert!(
        layer
            .motion_keyframes
            .last()
            .expect("non-empty motion")
            .frame
            == 6
    );
}

#[test]
fn acceptance_silk_ease_reference_values() {
    use psd_animator::silk_ease;
    let cases: [(f64, f64); 7] = [
        (0.0, 0.0),
        (0.1, 0.031312073941),
        (0.25, 0.228775933566),
        (0.5, 0.800415908251),
        (0.75, 0.965283321643),
        (0.9, 0.995224658330),
        (1.0, 1.0),
    ];
    for (progress, expected) in cases {
        let actual = silk_ease(progress);
        assert!(
            (actual - expected).abs() < 1e-3,
            "silk_ease({progress}) = {actual}, expected ≈ {expected}"
        );
    }
}

#[test]
fn acceptance_animator_response_envelope_shape() {
    let dir = tempfile::tempdir().expect("tempdir");
    let manifest = make_scripting_manifest();
    let container = AnimatorContainer::new();
    let orchestrate_path = write_scripting_manifest(dir.path(), &manifest);
    let req = AnimatorRequestVO::new(AnimatorOperationVO::ReadManifest)
        .with_manifest_path(orchestrate_path);
    let resp: AnimatorResponseVO = container
        .orchestrator()
        .execute(req)
        .expect("read manifest");
    assert!(resp.scripting_manifest.is_some());
    assert_eq!(resp.operation, AnimatorOperationVO::ReadManifest);
}

#[test]
fn acceptance_unknown_layer_type_rejected() {
    let dir = tempfile::tempdir().expect("tempdir");
    let mut manifest = make_scripting_manifest();
    manifest.layers[0].animation_type = "invalid".to_owned();
    let orchestrate_path = write_scripting_manifest(dir.path(), &manifest);
    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(orchestrate_path);
    let resp = AnimatorContainer::new().orchestrator().execute(req);
    assert!(resp.is_err());
}

#[test]
fn acceptance_invalid_source_direction_rejected_at_runner() {
    let mut manifest = make_scripting_manifest();
    manifest.layers[0].source_direction = "diagonal".to_owned();

    let container = AnimatorContainer::new();
    let req = AnimatorRequestVO::new(AnimatorOperationVO::CalculateTimeline)
        .with_scripting_manifest(manifest);
    let resp = container.orchestrator().execute(req);
    let err = resp.expect_err("invalid source_direction must be rejected");
    let message = format!("{err:?}");
    assert!(
        message.contains("Invalid source direction"),
        "error must name invalid direction: {message}"
    );
    assert!(
        message.contains("layer_0"),
        "error must carry layer id: {message}"
    );
}

/// B4: real `fx-hoodie.psd` acceptance — drives `ScriptingContainer` then
/// `AnimatorContainer` and locks the manifest values the Python pipeline
/// produces (1581 frames, 19 layers, brush 77-keyframe layers).
#[test]
fn acceptance_fx_hoodie_fixture_matches_python_parity() {
    let fixture_path = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join("fx-hoodie.psd");
    if !fixture_path.exists() {
        return;
    }
    let fixture_vo = psd_shared::taxonomy_path_vo::PsdFilePathVO::new(
        fixture_path.to_string_lossy().into_owned(),
    );
    let scripting_container = psd_scripting::ScriptingContainer::new();
    let scripting_req = psd_scripting::ScriptingRequestVO::orchestrate(fixture_vo);
    use psd_scripting::ScriptingAggregate;
    let scripting_resp = scripting_container
        .orchestrator()
        .execute(scripting_req)
        .expect("scripting orchestrate");
    let scripting_path = scripting_resp
        .manifest_path
        .expect("scripting manifest_path");
    let raw = std::fs::read_to_string(&scripting_path.value).expect("read scripting manifest");
    let scripting =
        psd_scripting::ScriptingManifest::from_json(&raw).expect("parse scripting manifest");

    // Scripting parity baseline.
    assert_eq!(scripting.total_frames, 1581);
    assert_eq!(scripting.fps, 30.0);
    assert_eq!(scripting.layers.len(), 19);
    let layer_2 = scripting
        .layers
        .iter()
        .find(|l| l.id == "layer_2")
        .expect("layer_2");
    assert_eq!(layer_2.animation_type, "brush");
    assert_eq!(layer_2.visible_range, (36, 126));
    let layer_3 = scripting
        .layers
        .iter()
        .find(|l| l.id == "layer_3")
        .expect("layer_3");
    assert_eq!(layer_3.animation_type, "brush");
    assert_eq!(layer_3.visible_range, (156, 246));

    // Animator parity through the same container path the pipeline uses.
    let dir = tempfile::tempdir().expect("tempdir");
    let input_path = dir.path().join("scripting-manifest.json");
    std::fs::write(&input_path, &raw).expect("write scripting manifest copy");
    let animator_container = AnimatorContainer::new();
    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(FilePath::from(input_path))
        .with_output_path(FilePath::from(dir.path().join("animator-manifest.json")));
    let resp = animator_container
        .orchestrator()
        .execute(req)
        .expect("animator orchestrate");
    let written = resp.manifest_path.expect("animator manifest_path");
    let araw = std::fs::read_to_string(&written.value).expect("read animator manifest");
    let animator =
        psd_animator::AnimatorManifestVO::from_json(&araw).expect("parse animator manifest");

    assert_eq!(animator.total_frames, 1581);
    assert_eq!(animator.fps, 30.0);
    assert_eq!(animator.layers.len(), 19);

    let a2 = animator.layers.get("layer_2").expect("animator layer_2");
    assert_eq!(a2.brush_keyframes.len(), 77);
    assert_eq!(a2.motion_keyframes.len(), 77);
    assert_eq!(a2.frame_range.start.value, 36);
    assert_eq!(a2.frame_range.end.value, 126);
    assert_eq!(a2.motion_keyframes.first().expect("first").frame, 35);
    assert_eq!(a2.motion_keyframes.last().expect("last").frame, 111);

    let a3 = animator.layers.get("layer_3").expect("animator layer_3");
    assert_eq!(a3.brush_keyframes.len(), 77);
    assert_eq!(a3.motion_keyframes.len(), 77);
    assert_eq!(a3.motion_keyframes.first().expect("first").frame, 155);
    assert_eq!(a3.motion_keyframes.last().expect("last").frame, 231);

    // Metadata carry-forward: scripting names/bounds/types/directions survive.
    for layer in &scripting.layers {
        let al = animator
            .layers
            .get(&layer.id)
            .expect("animator layer carries forward");
        assert_eq!(al.layer_id, layer.id);
        assert_eq!(al.name, layer.name);
        assert_eq!(al.animation_type, layer.animation_type);
        assert_eq!(al.source_direction.value, layer.source_direction);
        assert_eq!(al.frame_range.start.value, layer.visible_range.0 as i64);
        assert_eq!(al.frame_range.end.value, layer.visible_range.1 as i64);
    }
}
