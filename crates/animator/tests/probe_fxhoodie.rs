//! Temporary probe for fx-hoodie parity values (to be replaced by acceptance test).

use psd_animator::{AnimatorAggregate, AnimatorContainer, AnimatorOperationVO, AnimatorRequestVO};
use psd_scripting::ScriptingAggregate;
use psd_shared::taxonomy_common_vo::FilePath;

#[test]
fn probe_fx_hoodie_values() {
    let container = psd_scripting::ScriptingContainer::new();
    let fixture = std::path::PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join("fx-hoodie.psd");
    let fixture_vo =
        psd_shared::taxonomy_path_vo::PsdFilePathVO::new(fixture.to_string_lossy().into_owned());
    let req = psd_scripting::ScriptingRequestVO::orchestrate(fixture_vo);
    let resp = container
        .orchestrator()
        .execute(req)
        .expect("scripting orchestrate");
    let manifest_path = resp.manifest_path.expect("manifest_path");
    let raw = std::fs::read_to_string(&manifest_path.value).expect("read scripting manifest");
    let scripting = psd_scripting::ScriptingManifest::from_json(&raw).expect("parse scripting");
    println!(
        "SCRIPTING psd_path={:?} total_frames={} fps={} layers={}",
        scripting.psd_path,
        scripting.total_frames,
        scripting.fps,
        scripting.layers.len()
    );
    for l in &scripting.layers {
        println!(
            "  layer id={} type={} dir={} visible_range={:?}",
            l.id, l.animation_type, l.source_direction, l.visible_range
        );
    }
    let dir = tempfile::tempdir().expect("tempdir");
    let out = dir.path().join("scripting-manifest.json");
    std::fs::write(&out, raw).expect("write scripting manifest copy");
    let anim_container = AnimatorContainer::new();
    let areq = AnimatorRequestVO::new(AnimatorOperationVO::Orchestrate)
        .with_manifest_path(FilePath::from(out))
        .with_output_path(FilePath::from(dir.path().join("animator-manifest.json")));
    let aresp = anim_container
        .orchestrator()
        .execute(areq)
        .expect("animator orchestrate");
    let written = aresp.manifest_path.expect("manifest_path");
    let araw = std::fs::read_to_string(&written.value).expect("read animator manifest");
    let animator =
        psd_animator::AnimatorManifestVO::from_json(&araw).expect("parse animator manifest");
    println!(
        "ANIMATOR total_frames={} fps={} layers={}",
        animator.total_frames,
        animator.fps,
        animator.layers.len()
    );
    let mut ids: Vec<&String> = animator.layers.keys().collect();
    ids.sort();
    for id in &ids {
        let l = &animator.layers[id.as_str()];
        println!(
            "  {} type={} dir={} frame_range={}..={} motion={} brush={} drag={} first={:?} last={:?}",
            l.layer_id,
            l.animation_type,
            l.source_direction.value,
            l.frame_range.start.value,
            l.frame_range.end.value,
            l.motion_keyframes.len(),
            l.brush_keyframes.len(),
            l.drag_keyframes.len(),
            l.motion_keyframes.first().map(|k| (k.frame, k.x, k.y)),
            l.motion_keyframes.last().map(|k| (k.frame, k.x, k.y)),
        );
    }
}
