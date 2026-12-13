//! Dogfood test: exercises `ScriptingContainer` against live workspace fixtures (AES704).

use std::path::PathBuf;

use psd_scripting::{
    ScriptingAggregate, ScriptingContainer, ScriptingManifest, ScriptingRequestVO,
};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

fn fixture_path(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name)
}

#[test]
fn dogfood_scripting_live_fixtures_roundtrip() {
    let container = ScriptingContainer::new();
    let dir = tempfile::tempdir().expect("tempdir");

    for fixture in ["sycan-pants.psd", "sycan-front-shirt.psd", "fx-hoodie.psd"] {
        let path = fixture_path(fixture);
        if !path.is_file() {
            // Skip gracefully if live fixture assets are not present.
            continue;
        }
        let out = dir.path().join(format!("{fixture}.manifest.json"));
        let req = ScriptingRequestVO::orchestrate(PsdFilePathVO::new(
            path.to_string_lossy().into_owned(),
        ))
        .with_output_path(ManifestPathVO::new(out.to_string_lossy().into_owned()));
        let resp = container
            .orchestrator()
            .execute(req)
            .expect("dogfood orchestrate");
        let manifest_path = resp.manifest_path.expect("manifest_path");
        let manifest =
            ScriptingManifest::from_file(&manifest_path.value).expect("roundtrip manifest");
        assert!(!manifest.layers.is_empty());
        assert!(manifest.total_frames > 0);
    }
}
