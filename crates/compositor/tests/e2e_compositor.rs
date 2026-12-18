//! End-to-end tests for `psd-compositor` CPU rasterization over real PSD layers.

use std::path::PathBuf;

use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, Scale3, SceneFrame, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use psd_compositor::load_psd_root_layers;
use psd_compositor::utility_software_rasterizer::render_scene_software;

#[test]
fn e2e_rasterize_fixture_simple_layers_produces_non_empty_pixels() {
    let psd = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../..")
        .join("fixtures")
        .join("fixture-simple.psd");
    let records = load_psd_root_layers(&psd, None).expect("load fixture-simple.psd");
    assert!(!records.is_empty());

    let mut layers = Vec::new();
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
        layers.push(layer);
    }

    let container = SceneFrame::new(layers, CameraState::canonical(), (256, 256), 0)
        .expect("valid scene frame");
    let _ = container;
    let frame = SceneFrame::new(layers, CameraState::canonical(), (256, 256), 0)
        .expect("valid scene frame");
    let rgba = render_scene_software(&frame, None);
    assert_eq!(rgba.dimensions(), (256, 256));
    let non_transparent = rgba.pixels().filter(|p| p[3] > 0).count();
    assert!(
        non_transparent > 100,
        "expected substantial non-transparent pixel coverage, got {non_transparent}"
    );
}
