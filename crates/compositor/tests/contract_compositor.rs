//! Contract tests for `psd-compositor` public protocol seams.

use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};

use psd_compositor::contract_compositor_aggregate::CompositorAggregate;
use psd_compositor::contract_compositor_protocol::{
    ICanvasMappingProtocol, IRasterizerProtocol, ISurfaceDigestProtocol, NoopSurfaceDigestProtocol,
};
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind, SurfaceImageResolver,
};
use psd_compositor::taxonomy_compositor_vo::{CompositorOperationVO, CompositorRequestVO};
use psd_compositor::{
    CapabilitiesCanvasMapping, CapabilitiesSoftwareRasterizer, CompositorContainer,
};

struct CountingDigest(AtomicUsize);

impl ISurfaceDigestProtocol for CountingDigest {
    fn invalidate_digest_cache(&self) {
        self.0.fetch_add(1, Ordering::SeqCst);
    }
}

#[test]
fn compositor_container_exposes_aggregate_and_rasterizer() {
    let container = CompositorContainer::default();
    let agg: Arc<dyn CompositorAggregate> = container.orchestrator();
    let res = agg
        .execute(CompositorRequestVO {
            operation: CompositorOperationVO::GetActive,
            ..Default::default()
        })
        .expect("get_active should succeed");
    assert!(!res.active);

    let rasterizer: &Arc<dyn IRasterizerProtocol> = container.rasterizer();
    let frame =
        SceneFrame::new(Vec::new(), CameraState::canonical(), (64, 64), 0).expect("valid frame");
    let img = rasterizer.rasterize(&frame).expect("rasterize empty frame");
    assert_eq!(img.dimensions(), (64, 64));
}

#[test]
fn software_rasterizer_implements_irasterizer_protocol() {
    let rasterizer: Arc<dyn IRasterizerProtocol> = Arc::new(CapabilitiesSoftwareRasterizer::new());
    let mut layer = SceneLayer::new("bg", "Background", SceneLayerKind::Canvas, String::new())
        .expect("valid layer");
    layer.image_data = Some(image::RgbaImage::from_pixel(
        32,
        32,
        image::Rgba([10, 20, 30, 255]),
    ));
    let frame =
        SceneFrame::new(vec![layer], CameraState::canonical(), (32, 32), 0).expect("valid frame");
    let img = rasterizer.rasterize(&frame).expect("rasterize");
    assert_eq!(img.dimensions(), (32, 32));
}

struct StubResolver(image::RgbaImage);

impl SurfaceImageResolver for StubResolver {
    fn resolve_layer_image(&self, _layer: &SceneLayer) -> image::RgbaImage {
        self.0.clone()
    }
}

#[test]
fn software_rasterizer_rasterize_with_resolver_uses_injected_surface_resolver() {
    let rasterizer = CapabilitiesSoftwareRasterizer::new();
    let layer = SceneLayer::new("stub", "Stub", SceneLayerKind::Canvas, String::new())
        .expect("valid layer");
    let frame =
        SceneFrame::new(vec![layer], CameraState::canonical(), (32, 32), 0).expect("valid frame");
    let resolver = StubResolver(image::RgbaImage::from_pixel(
        32,
        32,
        image::Rgba([42, 84, 126, 255]),
    ));
    let img = rasterizer
        .rasterize_with_resolver(&frame, Some(&resolver))
        .expect("rasterize_with_resolver");
    assert_eq!(img.dimensions(), (32, 32));
    assert_eq!(img.get_pixel(16, 16), &image::Rgba([42, 84, 126, 255]));
}

#[test]
fn surface_digest_protocol_dispatches_and_noop_succeeds() {
    let counting = CountingDigest(AtomicUsize::new(0));
    let seam: &dyn ISurfaceDigestProtocol = &counting;
    seam.invalidate_digest_cache();
    seam.invalidate_digest_cache();
    assert_eq!(counting.0.load(Ordering::SeqCst), 2);

    let noop = NoopSurfaceDigestProtocol;
    noop.invalidate_digest_cache();
}

#[test]
fn canvas_mapping_protocol_builds_valid_mapping() {
    let cap: Arc<dyn ICanvasMappingProtocol> = Arc::new(CapabilitiesCanvasMapping::new());
    let mapping = cap.build_canvas_mapping((1080, 1920), (1920, 1080), (0, 0), None);
    assert_eq!(mapping.output_size, (1080, 1920));
    assert_eq!(mapping.document_rect.right, 1080.0);
    assert_eq!(mapping.document_rect.bottom, 1920.0);
}
