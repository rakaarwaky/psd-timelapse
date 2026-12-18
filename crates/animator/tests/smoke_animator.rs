//! Smoke test: Animator container boots and animates a fixture under 5 seconds (AES704).

use std::time::Instant;

use psd_animator::{
    AnimatorAggregate, AnimatorContainer, AnimatorManifestVO, AnimatorOperationVO,
    AnimatorRequestVO,
};
use psd_shared::taxonomy_common_vo::FilePath;

#[test]
fn smoke_container_boots_and_animates_fixture() {
    let started = Instant::now();
    let container = AnimatorContainer::new();

    // Build a minimal scripting manifest and run the full pipeline.
    let dir = tempfile::tempdir().expect("tempdir");
    let manifest = psd_scripting::ScriptingManifest {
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
    };

    let input_path = dir.path().join("scripting-manifest.json");
    std::fs::write(&input_path, manifest.to_json().expect("serialize")).expect("write input");

    let req = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(FilePath::from(input_path.clone()))
        .with_output_path(FilePath::from(dir.path().join("animator-manifest.json")));
    let resp = container
        .orchestrator()
        .execute(req)
        .expect("orchestrate smoke");

    let animator_path = resp.manifest_path.expect("animator manifest_path");
    let raw = std::fs::read_to_string(&animator_path.value).expect("read animator manifest");
    let animator = AnimatorManifestVO::from_json(&raw).expect("parse animator manifest");
    let elapsed = started.elapsed();

    assert_eq!(animator.total_frames, 6);
    assert_eq!(animator.fps, 30.0);
    assert_eq!(animator.layers.len(), 1);
    assert!(animator.layers.contains_key("layer_0"));
    assert!(
        elapsed.as_secs_f64() < 5.0,
        "boot+animate took {:.2}s",
        elapsed.as_secs_f64()
    );
}
