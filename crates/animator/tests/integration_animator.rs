//! Integration tests wiring protocols together through the animator orchestrator.

use std::sync::Arc;

use psd_animator::{
    AnimatorAggregate, AnimatorCapability, AnimatorOperationVO, AnimatorOrchestrator,
    AnimatorRequestVO, BrushPathAnimator, CapabilitiesCameraProjection, DragPathAnimator,
    ICameraProjectionProtocol, ManifestWriter,
};
use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;

fn write_scripting_manifest(dir: &std::path::Path, manifest: &ScriptingManifest) -> FilePath {
    let json = manifest.to_json().expect("serialize scripting manifest");
    let out = dir.join("scripting-manifest.json");
    std::fs::write(&out, json).expect("write scripting manifest");
    FilePath::from(out)
}

fn make_brush_manifest() -> ScriptingManifest {
    ScriptingManifest {
        canvas: None,
        psd_path: Some("sycan-front-shirt.psd".to_owned()),
        total_frames: 6,
        fps: 30.0,
        duration_seconds: 0.2,
        layers: vec![psd_scripting::LayerManifest {
            id: "layer_0".to_owned(),
            name: "front-shirt".to_owned(),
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

fn make_drag_manifest() -> ScriptingManifest {
    ScriptingManifest {
        canvas: None,
        psd_path: Some("sycan-pants.psd".to_owned()),
        total_frames: 6,
        fps: 30.0,
        duration_seconds: 0.2,
        layers: vec![psd_scripting::LayerManifest {
            id: "layer_0".to_owned(),
            name: "pants".to_owned(),
            bounds: psd_shared::taxonomy_common_vo::Rect2D {
                x: 0.0,
                y: 0.0,
                width: 1500.0,
                height: 1500.0,
            },
            visible: true,
            sequence_folder: "layer_0/".to_owned(),
            animation_type: psd_shared::taxonomy_common_vo::AnimationTypeVO::Drag,
            motion: "bottom-to-top".to_owned(),
            source_direction: "bottom".to_owned(),
            visible_range: (0, 6),
            duration: 0.2,
            clip_duration: 0.0,
            blend_mode: "normal".to_owned(),
            mask_texture_path: None,
        }],
    }
}

#[test]
fn integration_brush_animator_through_orchestrator() {
    let dir = tempfile::tempdir().expect("tempdir");
    let writer = Arc::new(ManifestWriter::new());
    let drag = Arc::new(DragPathAnimator::new());
    let brush = Arc::new(BrushPathAnimator::new());
    let camera: Arc<dyn ICameraProjectionProtocol> = Arc::new(CapabilitiesCameraProjection);
    let cap = Arc::new(AnimatorCapability::new(
        writer.clone(),
        drag.clone(),
        brush.clone(),
        camera.clone(),
    ));
    let orchestrator = AnimatorOrchestrator::new(writer.clone(), cap);
    let path = write_scripting_manifest(dir.path(), &make_brush_manifest());
    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(path)
        .with_output_path(FilePath::from(dir.path().join("camera-manifest.json")));
    let resp = orchestrator.execute(req).expect("orchestrate brush");
    assert!(resp.manifest_path.is_some());
}

#[test]
fn integration_drag_animator_through_orchestrator() {
    let dir = tempfile::tempdir().expect("tempdir");
    let writer = Arc::new(ManifestWriter::new());
    let drag = Arc::new(DragPathAnimator::new());
    let brush = Arc::new(BrushPathAnimator::new());
    let camera: Arc<dyn ICameraProjectionProtocol> = Arc::new(CapabilitiesCameraProjection);
    let cap = Arc::new(AnimatorCapability::new(
        writer.clone(),
        drag.clone(),
        brush.clone(),
        camera.clone(),
    ));
    let orchestrator = AnimatorOrchestrator::new(writer.clone(), cap);
    let path = write_scripting_manifest(dir.path(), &make_drag_manifest());
    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(path)
        .with_output_path(FilePath::from(dir.path().join("camera-manifest.json")));
    let resp = orchestrator.execute(req).expect("orchestrate drag");
    assert!(resp.manifest_path.is_some());
}

#[test]
fn integration_read_manifest_roundtrips_scripting_json() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = psd_animator::AnimatorContainer::new();
    let path = write_scripting_manifest(dir.path(), &make_brush_manifest());
    let req = AnimatorRequestVO::new(AnimatorOperationVO::ReadManifest)
        .with_manifest_path(path)
        .with_output_path(FilePath::from(dir.path().join("camera-manifest.json")));
    let resp = container
        .orchestrator()
        .execute(req)
        .expect("read manifest");
    let scripting = resp.scripting_manifest.expect("scripting manifest");
    assert_eq!(scripting.total_frames, 6);
    assert_eq!(scripting.fps, 30.0);
    assert_eq!(scripting.layers.len(), 1);
}

#[test]
fn integration_calculate_timeline_produces_contiguous_keyframes() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = psd_animator::AnimatorContainer::new();
    let mut manifest = make_brush_manifest();
    manifest.total_frames = 12;
    manifest.layers[0].visible_range = (2, 11);
    manifest.layers[0].duration = 0.3;
    let path = write_scripting_manifest(dir.path(), &manifest);
    let req = AnimatorRequestVO::new(AnimatorOperationVO::ReadManifest)
        .with_manifest_path(path)
        .with_output_path(FilePath::from(dir.path().join("camera-manifest.json")));
    let read_resp = container.orchestrator().execute(req).expect("read");
    let scripting = read_resp.scripting_manifest.expect("scripting");
    let calc_req = AnimatorRequestVO::new(AnimatorOperationVO::CalculateTimeline)
        .with_scripting_manifest(scripting);
    let calc_resp = container
        .orchestrator()
        .execute(calc_req)
        .expect("calculate");
    let animator = calc_resp.animator_manifest.expect("animator manifest");
    let layer = animator.layers.get("layer_0").expect("layer_0");
    assert!(!layer.motion_keyframes.is_empty());
    // Frames should be contiguous from lead-in through end.
    let frames: Vec<i64> = layer.motion_keyframes.iter().map(|k| k.frame).collect();
    for pair in frames.windows(2) {
        assert_eq!(pair[1], pair[0] + 1, "non-contiguous frames: {frames:?}");
    }
}
