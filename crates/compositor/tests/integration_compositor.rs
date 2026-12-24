//! Integration tests for `psd-compositor` with real PSD fixtures.

use std::path::PathBuf;
use std::sync::Arc;

use psd_animator::build_animator_orchestrator;
use psd_compositor::CompositorContainer;
use psd_compositor::taxonomy_compositor_vo::{CompositorOperationVO, CompositorRequestVO};
use psd_scripting::build_scripting_orchestrator;
use psd_scripting::{
    CapabilitiesLayerClassifier, CapabilitiesManifestWriter, CapabilitiesPsdAdapter,
    CapabilitiesTimelineCalculator,
};

fn fixture_path(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .join("fixtures")
        .join(name)
}

fn wired_container() -> CompositorContainer {
    CompositorContainer::new().with_aggregates(
        Arc::new(build_scripting_orchestrator(
            Arc::new(CapabilitiesPsdAdapter::new()),
            Arc::new(CapabilitiesLayerClassifier::new()),
            Arc::new(CapabilitiesTimelineCalculator::new()),
            Arc::new(CapabilitiesManifestWriter::new()),
        )),
        Arc::new(build_animator_orchestrator(None, None, None)),
    )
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
    let container = wired_container();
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
