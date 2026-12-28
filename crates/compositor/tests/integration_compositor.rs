//! Integration tests for `psd-compositor` with real PSD fixtures.

#[path = "fixture_compositor_container.rs"]
mod common;

use std::path::PathBuf;

use psd_compositor::{CompositorOperationVO, CompositorRequestVO};

fn fixture_path(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .join("fixtures")
        .join(name)
}

#[test]
fn fixture_files_exist() {
    let names = ["fixture-complex.psd", "empty.psd", "corrupt.psd"];
    for name in names {
        assert!(fixture_path(name).exists(), "missing fixture {name}");
    }
}

#[test]
fn container_wires_all_subsystems_cleanly() {
    let container = common::wired_container();
    let agg = container.orchestrator().expect("orchestrator wired");
    let response = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::GetStage,
            ..Default::default()
        })
        .expect("get_stage");
    assert_eq!(
        response.stage,
        psd_shared::taxonomy_pipeline_state_vo::PipelineStage::Idle
    );
}
