//! Contract tests for `psd-compositor` public aggregate seam and CPU rasterizer.

use std::sync::Arc;

use psd_animator::build_animator_orchestrator;
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind, SurfaceImageResolver,
};
use psd_compositor::taxonomy_compositor_vo::{
    CompositorOperationVO, CompositorRequestVO,
};
use psd_compositor::utility_software_rasterizer::render_scene_software;
use psd_compositor::CompositorContainer;
use psd_scripting::build_scripting_orchestrator;
use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;
use psd_scripting::{
    CapabilitiesLayerClassifier, CapabilitiesManifestWriter, CapabilitiesPsdAdapter,
    CapabilitiesTimelineCalculator,
};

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
fn aggregate_get_active_and_get_stage_succeed_on_wired_container() {
    let container = wired_container();
    let agg = container.orchestrator().expect("orchestrator wired");
    let res = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::GetActive,
            ..Default::default()
        })
        .expect("get_active should succeed");
    assert!(!res.active);

    let stage_res = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::GetStage,
            ..Default::default()
        })
        .expect("get_stage should succeed");
    assert_eq!(stage_res.stage, PipelineStage::Idle);
}

#[test]
fn software_rasterizer_rasterizes_layer_inline_pixels() {
    let mut layer = SceneLayer::new("bg", "Background", SceneLayerKind::Canvas, String::new())
        .expect("valid layer");
    layer.image_data = Some(image::RgbaImage::from_pixel(
        32,
        32,
        image::Rgba([10, 20, 30, 255]),
    ));
    let frame =
        SceneFrame::new(vec![layer], CameraState::canonical(), (32, 32), 0).expect("valid frame");
    let img = render_scene_software(&frame, None);
    assert_eq!(img.dimensions(), (32, 32));
}

struct StubResolver(image::RgbaImage);

impl SurfaceImageResolver for StubResolver {
    fn resolve_layer_image(&self, _layer: &SceneLayer) -> image::RgbaImage {
        self.0.clone()
    }
}

#[test]
fn render_scene_software_uses_injected_surface_resolver() {
    let layer = SceneLayer::new("stub", "Stub", SceneLayerKind::Canvas, String::new())
        .expect("valid layer");
    let frame =
        SceneFrame::new(vec![layer], CameraState::canonical(), (32, 32), 0).expect("valid frame");
    let resolver = StubResolver(image::RgbaImage::from_pixel(
        32,
        32,
        image::Rgba([42, 84, 126, 255]),
    ));
    let img = render_scene_software(&frame, Some(&resolver));
    assert_eq!(img.dimensions(), (32, 32));
    assert_eq!(img.get_pixel(16, 16), &image::Rgba([42, 84, 126, 255]));
}
