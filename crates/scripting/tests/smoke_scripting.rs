//! Smoke test: Scripting container boots and validates a fixture under 5 seconds (AES704).

use std::path::PathBuf;
use std::time::Instant;

use psd_scripting::{ScriptingAggregate, ScriptingContainer, ScriptingRequestVO};
use psd_shared::taxonomy_path_vo::PsdFilePathVO;

fn fixture_vo(name: &str) -> PsdFilePathVO {
    let path = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name);
    PsdFilePathVO::new(path.to_string_lossy().into_owned())
}

#[test]
fn smoke_container_boots_and_validates_fixture() {
    let started = Instant::now();
    let container = ScriptingContainer::new();
    let resp = container
        .orchestrator()
        .execute(ScriptingRequestVO::validate_psd(fixture_vo(
            "sycan-front-shirt.psd",
        )))
        .expect("validate fixture");
    let elapsed = started.elapsed();

    let info = resp.psd_info.expect("psd_info");
    assert_eq!((info.width, info.height), (1500, 1500));
    assert!(
        elapsed.as_secs_f64() < 5.0,
        "boot+validate took {:.2}s",
        elapsed.as_secs_f64()
    );
}
