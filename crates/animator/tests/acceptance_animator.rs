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
        canvas: None,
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
            animation_type: psd_shared::taxonomy_common_vo::AnimationTypeVO::Brush,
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
    let read_req = AnimatorRequestVO::new(AnimatorOperationVO::ReadManifest)
        .with_manifest_path(orchestrate_path.clone());
    let read_resp = container.orchestrator().execute(read_req).expect("read");
    let scripting = read_resp.scripting_manifest.expect("scripting manifest");
    let calc_req = AnimatorRequestVO::new(AnimatorOperationVO::CalculateTimeline)
        .with_scripting_manifest(scripting);
    let calc_resp = container
        .orchestrator()
        .execute(calc_req)
        .expect("calculate");
    let animator = calc_resp.animator_manifest.expect("animator manifest");
    let raw = animator.to_json().expect("serialize animator manifest");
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
    // The Python animator schema is the base set; the Rust animator additionally
    // emits the animator-owned camera payload the compositor consumes.
    let expected_top: BTreeSet<&str> = [
        "fps",
        "layers",
        "total_frames",
        "duration_seconds",
        "camera_framing_config",
    ]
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
    let manifest = make_scripting_manifest();
    let raw = manifest.to_json().expect("serialize").replace(
        "\"animation_type\": \"brush\"",
        "\"animation_type\": \"invalid\"",
    );
    assert!(raw.contains("\"invalid\""), "replacement did not apply");
    let path = dir.path().join("invalid-animation-type.json");
    std::fs::write(&path, raw).expect("write manifest");
    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(FilePath::from(path));
    let resp = AnimatorContainer::new().orchestrator().execute(req);
    assert!(resp.is_err());
}

#[test]
fn acceptance_non_canonical_animation_type_rejected() {
    // Fail-fast: the typed enum only accepts the canonical lowercase spelling;
    // a case-drifted value such as `"Brush"` is rejected at manifest parse time.
    let dir = tempfile::tempdir().expect("tempdir");
    let manifest = make_scripting_manifest();
    let raw = manifest.to_json().expect("serialize").replace(
        "\"animation_type\": \"brush\"",
        "\"animation_type\": \"Brush\"",
    );
    assert!(raw.contains("\"Brush\""), "replacement did not apply");
    let path = dir.path().join("drifted-animation-type.json");
    std::fs::write(&path, raw).expect("write manifest");
    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(FilePath::from(path));
    let resp = AnimatorContainer::new().orchestrator().execute(req);
    assert!(resp.is_err());
}
