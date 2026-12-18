//! End-to-end tests: full animator pipeline against fixtures (AES704).

use std::path::Path;

use psd_animator::{AnimatorAggregate, AnimatorContainer, AnimatorOperationVO, AnimatorRequestVO};
use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;

fn write_scripting_manifest(dir: &Path, manifest: &ScriptingManifest) -> FilePath {
    let json = manifest.to_json().expect("serialize scripting manifest");
    let out = dir.join("scripting-manifest.json");
    std::fs::write(&out, json).expect("write scripting manifest");
    FilePath::from(out)
}

fn make_brush_manifest() -> ScriptingManifest {
    ScriptingManifest {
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

fn make_drag_manifest() -> ScriptingManifest {
    ScriptingManifest {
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
            animation_type: "drag".to_owned(),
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

fn make_none_manifest() -> ScriptingManifest {
    ScriptingManifest {
        psd_path: Some("empty.psd".to_owned()),
        total_frames: 6,
        fps: 30.0,
        duration_seconds: 0.2,
        layers: vec![psd_scripting::LayerManifest {
            id: "layer_0".to_owned(),
            name: "empty".to_owned(),
            bounds: psd_shared::taxonomy_common_vo::Rect2D {
                x: 0.0,
                y: 0.0,
                width: 1500.0,
                height: 1500.0,
            },
            visible: true,
            sequence_folder: "layer_0/".to_owned(),
            animation_type: "none".to_owned(),
            motion: "".to_owned(),
            source_direction: "center".to_owned(),
            visible_range: (0, 6),
            duration: 0.2,
            clip_duration: 0.0,
            blend_mode: "normal".to_owned(),
            mask_texture_path: None,
        }],
    }
}

#[test]
fn e2e_brush_animator_writes_valid_manifest() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = AnimatorContainer::new();
    let manifest = make_brush_manifest();
    let path = write_scripting_manifest(dir.path(), &manifest);
    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(path)
        .with_output_path(FilePath::from(dir.path().join("animator-manifest.json")));
    let resp = container
        .orchestrator()
        .execute(req)
        .expect("orchestrate brush");
    let written = resp.manifest_path.expect("manifest_path");
    assert!(written.value.ends_with("animator-manifest.json"));
    let raw = std::fs::read_to_string(&written.value).expect("read animator manifest");
    let animator =
        psd_animator::AnimatorManifestVO::from_json(&raw).expect("parse animator manifest");
    assert_eq!(animator.total_frames, 6);
    let layer = animator.layers.get("layer_0").expect("layer_0");
    assert!(!layer.motion_keyframes.is_empty());
    assert!(!layer.brush_keyframes.is_empty());
}

#[test]
fn e2e_drag_animator_writes_valid_manifest() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = AnimatorContainer::new();
    let manifest = make_drag_manifest();
    let path = write_scripting_manifest(dir.path(), &manifest);
    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(path)
        .with_output_path(FilePath::from(dir.path().join("animator-manifest.json")));
    let resp = container
        .orchestrator()
        .execute(req)
        .expect("orchestrate drag");
    let written = resp.manifest_path.expect("manifest_path");
    let raw = std::fs::read_to_string(&written.value).expect("read animator manifest");
    let animator =
        psd_animator::AnimatorManifestVO::from_json(&raw).expect("parse animator manifest");
    assert_eq!(animator.total_frames, 6);
    let layer = animator.layers.get("layer_0").expect("layer_0");
    assert!(!layer.motion_keyframes.is_empty());
    assert!(!layer.drag_keyframes.is_empty());
}

#[test]
fn e2e_none_animator_writes_valid_manifest_without_keyframes() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = AnimatorContainer::new();
    let manifest = make_none_manifest();
    let path = write_scripting_manifest(dir.path(), &manifest);
    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(path)
        .with_output_path(FilePath::from(dir.path().join("animator-manifest.json")));
    let resp = container
        .orchestrator()
        .execute(req)
        .expect("orchestrate none");
    let written = resp.manifest_path.expect("manifest_path");
    let raw = std::fs::read_to_string(&written.value).expect("read animator manifest");
    let animator =
        psd_animator::AnimatorManifestVO::from_json(&raw).expect("parse animator manifest");
    assert_eq!(animator.total_frames, 6);
    let layer = animator.layers.get("layer_0").expect("layer_0");
    // BG_FADE_ENABLED = false by default; "none" layers keep empty keyframes.
    assert!(layer.motion_keyframes.is_empty());
    assert!(layer.brush_keyframes.is_empty());
    assert!(layer.drag_keyframes.is_empty());
}

#[test]
fn e2e_multiple_layers_all_anim_types() {
    let dir = tempfile::tempdir().expect("tempdir");
    let container = AnimatorContainer::new();
    let mut manifest = make_brush_manifest();
    manifest.layers.push(psd_scripting::LayerManifest {
        id: "layer_1".to_owned(),
        name: "drag-layer".to_owned(),
        bounds: psd_shared::taxonomy_common_vo::Rect2D {
            x: 100.0,
            y: 200.0,
            width: 300.0,
            height: 400.0,
        },
        visible: true,
        sequence_folder: "layer_1/".to_owned(),
        animation_type: "drag".to_owned(),
        motion: "bottom-to-top".to_owned(),
        source_direction: "bottom".to_owned(),
        visible_range: (0, 6),
        duration: 0.2,
        clip_duration: 0.0,
        blend_mode: "normal".to_owned(),
        mask_texture_path: None,
    });
    let path = write_scripting_manifest(dir.path(), &manifest);
    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(path)
        .with_output_path(FilePath::from(dir.path().join("animator-manifest.json")));
    let resp = container
        .orchestrator()
        .execute(req)
        .expect("orchestrate mixed");
    let written = resp.manifest_path.expect("manifest_path");
    let raw = std::fs::read_to_string(&written.value).expect("read animator manifest");
    let animator =
        psd_animator::AnimatorManifestVO::from_json(&raw).expect("parse animator manifest");
    assert_eq!(animator.layers.len(), 2);
    assert!(!animator.layers["layer_0"].brush_keyframes.is_empty());
    assert!(!animator.layers["layer_1"].drag_keyframes.is_empty());
}
