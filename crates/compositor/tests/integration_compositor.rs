//! Integration tests for `psd-compositor` with real PSD fixtures and CPU rasterizer.

use std::path::PathBuf;
use std::sync::Arc;

use psd_animator::build_animator_orchestrator;
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, Scale3, SceneFrame, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use psd_compositor::taxonomy_compositor_vo::{CompositorOperationVO, CompositorRequestVO};
use psd_compositor::utility_software_rasterizer::render_scene_software;
use psd_compositor::{CompositorContainer, load_psd_root_layers};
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
fn load_psd_root_layers_and_rasterize_fixture_complex() {
    let psd = fixture_path("fixture-complex.psd");
    let records = load_psd_root_layers(&psd, None).expect("load fixture-complex.psd");
    assert!(!records.is_empty(), "fixture must yield root layers");

    let mut scene_layers = Vec::new();
    for (idx, (id, (_bbox, record))) in records.iter().enumerate() {
        let mut layer = SceneLayer::new(
            id.clone(),
            record.display_name.clone(),
            SceneLayerKind::Design,
            String::new(),
        )
        .expect("valid layer");
        layer.transform = SceneTransform::new(
            Vector3::new(0.0, 0.0, -(idx as f32)),
            Default::default(),
            Scale3::new(1.0, 1.0, 1.0),
        );
        layer.image_data = Some(record.image.clone());
        layer.visible = record.is_visible;
        scene_layers.push(layer);
    }

    let frame = SceneFrame::new(scene_layers, CameraState::canonical(), (256, 256), 0)
        .expect("valid scene frame");
    let direct = render_scene_software(&frame, None);
    assert_eq!(direct.dimensions(), (256, 256));
    let non_transparent = direct.pixels().filter(|p| p[3] > 0).count();
    assert!(
        non_transparent > 100,
        "expected substantial non-transparent coverage, got {non_transparent}"
    );
}

#[test]
fn load_psd_root_layers_handles_empty_and_complex_fixtures() {
    let empty_psd = fixture_path("empty.psd");
    let empty_records = load_psd_root_layers(&empty_psd, None).expect("load empty.psd");
    assert!(
        empty_records.len() <= 1,
        "empty.psd should have zero or minimal layers, got {}",
        empty_records.len()
    );

    let fx_psd = fixture_path("fixture-complex.psd");
    let fx_records = load_psd_root_layers(&fx_psd, None).expect("load fixture-complex.psd");
    assert!(
        !fx_records.is_empty(),
        "fixture-complex.psd must yield root layers"
    );
    let mut layers = Vec::new();
    for (idx, (id, (bbox, record))) in fx_records.iter().enumerate() {
        assert!(bbox.2 >= bbox.0 && bbox.3 >= bbox.1);
        let mut layer = SceneLayer::new(
            id.clone(),
            record.display_name.clone(),
            SceneLayerKind::Design,
            String::new(),
        )
        .expect("valid layer");
        layer.transform = SceneTransform::new(
            Vector3::new(0.0, 0.0, -(idx as f32)),
            Default::default(),
            Scale3::new(1.0, 1.0, 1.0),
        );
        layer.image_data = Some(record.image.clone());
        layer.visible = record.is_visible;
        layers.push(layer);
    }
    let frame = SceneFrame::new(layers, CameraState::canonical(), (256, 256), 0)
        .expect("valid scene frame");
    let img = render_scene_software(&frame, None);
    assert_eq!(img.dimensions(), (256, 256));
    assert!(img.pixels().any(|p| p[3] > 0));
}

#[test]
fn load_psd_root_layers_rejects_corrupt_fixture() {
    let psd = fixture_path("corrupt.psd");
    assert!(load_psd_root_layers(&psd, None).is_err());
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
