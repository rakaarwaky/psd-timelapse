//! TEMPORARY baseline-dump test (task 1.2). Deleted in task 9.4.

use std::path::PathBuf;

use psd_scripting::{ScriptingAggregate, ScriptingContainer, ScriptingRequestVO};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

fn fixture_vo(name: &str) -> PsdFilePathVO {
    let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name);
    PsdFilePathVO::new(path.to_string_lossy().into_owned())
}

#[test]
fn zz_tmp_dump_baseline_manifests() {
    let container = ScriptingContainer::new();
    let scratch =
        PathBuf::from("/home/raka/.hermes/profiles/psd-timelapse/cache/scratch/scripting-baseline");
    std::fs::create_dir_all(&scratch).expect("create scratch dir");
    for fixture in ["fixture-simple.psd", "fixture-complex.psd"] {
        let out = scratch.join(format!("{fixture}.manifest.json"));
        let req = ScriptingRequestVO::orchestrate(fixture_vo(fixture))
            .with_output_path(ManifestPathVO::new(out.to_string_lossy().into_owned()));
        let resp = container
            .orchestrator()
            .execute(req)
            .expect("orchestrate baseline fixture");
        let written = resp.manifest_path.expect("manifest_path");
        assert_eq!(
            PathBuf::from(&written.value),
            out,
            "baseline manifest should land in scratch dir"
        );
    }
}
