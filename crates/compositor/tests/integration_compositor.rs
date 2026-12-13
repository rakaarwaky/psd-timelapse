//! Integration tests for `psd-compositor` with real PSD fixtures and CPU rasterizer.

use std::path::PathBuf;

use psd_compositor::contract_compositor_protocol::IRasterizerProtocol;
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, Scale3, SceneFrame, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use psd_compositor::{
    CapabilitiesSoftwareRasterizer, CompositorContainer, load_psd_root_layers,
    render_scene_software,
};

fn fixture_path(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .join("fixtures")
        .join(name)
}

#[test]
fn load_psd_root_layers_and_rasterize_sycan_pants_fixture() {
    let psd = fixture_path("sycan-pants.psd");
    let records = load_psd_root_layers(&psd, None).expect("load sycan-pants.psd");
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
    let via_protocol = CapabilitiesSoftwareRasterizer::new()
        .rasterize(&frame)
        .expect("rasterize via IRasterizerProtocol");
    assert_eq!(direct.dimensions(), (256, 256));
    assert_eq!(direct.as_raw(), via_protocol.as_raw());
}

#[test]
fn load_psd_root_layers_rejects_corrupt_fixture() {
    let psd = fixture_path("corrupt.psd");
    assert!(load_psd_root_layers(&psd, None).is_err());
}

#[test]
fn container_wires_all_subsystems_cleanly() {
    let container = CompositorContainer::default();
    assert!(!container.concrete_orchestrator().active());
}
