use std::collections::BTreeSet;
use std::path::PathBuf;

use psd_scripting::{
    ScriptingAggregate, ScriptingContainer, ScriptingManifest, ScriptingRequestVO,
};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

#[test]
fn probe_fixture_simple() {
    let container = ScriptingContainer::new();
    let dir = tempfile::tempdir().expect("tempdir");
    let out = dir.path().join("probe.json");
    let req = ScriptingRequestVO::orchestrate(PsdFilePathVO::new(
        PathBuf::from(env!("CARGO_MANIFEST_DIR"))
            .join("../..")
            .join("fixtures")
            .join("fixture-simple.psd")
            .to_string_lossy()
            .into_owned(),
    ))
    .with_output_path(ManifestPathVO::new(out.to_string_lossy().into_owned()));
    let resp = container.orchestrator().execute(req).expect("orch");
    let raw = std::fs::read_to_string(resp.manifest_path.unwrap().value).unwrap();
    let manifest = ScriptingManifest::from_json(&raw).expect("deserialize ScriptingManifest");
    println!("TOTAL_FRAMES={}", manifest.total_frames);
    println!("FPS={}", manifest.fps);
    println!("DURATION={}", manifest.duration_seconds);
    println!("LAYERS={}", manifest.layers.len());
    for l in &manifest.layers {
        println!(
            "LAYER id={} name={} bounds=({}, {}, {}, {}) anim={} motion={} dir={} range={:?} dur={} clip={} blend={:?} mask={:?}",
            l.id,
            l.name,
            l.bounds.x,
            l.bounds.y,
            l.bounds.width,
            l.bounds.height,
            l.animation_type,
            l.motion,
            l.source_direction,
            l.visible_range,
            l.duration,
            l.clip_duration,
            l.blend_mode,
            l.mask_texture_path,
        );
    }
    let raw_val: serde_json::Value = serde_json::from_str(&raw).expect("parse raw json");
    let top: BTreeSet<&str> = raw_val
        .as_object()
        .expect("top-level json object")
        .keys()
        .map(String::as_str)
        .collect();
    println!("TOP_KEYS={:?}", top);
    let lk: BTreeSet<&str> = raw_val["layers"][0]
        .as_object()
        .expect("layer json object")
        .keys()
        .map(String::as_str)
        .collect();
    println!("LAYER_KEYS={:?}", lk);
}
