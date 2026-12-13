//! Integration tests for `RenderContainer`, `CapabilitiesSurfaceManager`, and `RendererOrchestrator`.

use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind,
};
use psd_render::{
    CapabilitiesRasterizerAdapter, CapabilitiesRenderContext, CapabilitiesSurfaceManager,
    IRenderContextProtocol, ISurfaceManagerProtocol, RenderBackendKind, RenderContainer,
    RenderDeviceConfigVO, RendererOperationVO, RendererRequestVO,
};

#[test]
fn integration_surface_manager_lru_and_oversized_guard() {
    let sm = CapabilitiesSurfaceManager::new(2);
    let mut l1 = SceneLayer::new("l1", "One", SceneLayerKind::Design, "").expect("l1");
    l1.image_data = Some(image::RgbaImage::from_pixel(
        4,
        4,
        image::Rgba([255, 0, 0, 255]),
    ));
    let mut l2 = SceneLayer::new("l2", "Two", SceneLayerKind::Design, "").expect("l2");
    l2.image_data = Some(image::RgbaImage::from_pixel(
        4,
        4,
        image::Rgba([0, 255, 0, 255]),
    ));
    let mut l3 = SceneLayer::new("l3", "Three", SceneLayerKind::Design, "").expect("l3");
    l3.image_data = Some(image::RgbaImage::from_pixel(
        4,
        4,
        image::Rgba([0, 0, 255, 255]),
    ));

    let h1 = sm.surface_handle(&l1).expect("handle 1");
    assert!(h1.cached);
    let _ = sm.surface_handle(&l2).expect("handle 2");
    let _ = sm.surface_handle(&l3).expect("handle 3");

    let (entries, bytes) = sm.cache_stats();
    assert!(entries <= 2);
    assert!(bytes > 0);
    sm.release();
    assert_eq!(sm.cache_stats(), (0, 0));
}

#[test]
fn integration_render_context_session_lifecycle() {
    let ctx = CapabilitiesRenderContext::default();
    let backend = ctx.probe_backend();
    assert!(matches!(
        backend,
        RenderBackendKind::Gpu | RenderBackendKind::Cpu
    ));

    let cfg = RenderDeviceConfigVO::new(64, 64).expect("valid config");
    let session = ctx.acquire_session(cfg).expect("acquire session");
    assert!(session.active);
    assert_eq!(session.context.width, 64);
    assert_eq!(session.context.height, 64);

    ctx.release_session();
}

#[test]
fn integration_container_wires_cpu_and_gpu_rasterizer_adapter() {
    let cpu_container = RenderContainer::new("ffmpeg", Some("cpu"));
    let mut layer = SceneLayer::new("bg", "Background", SceneLayerKind::Canvas, "").expect("bg");
    layer.image_data = Some(image::RgbaImage::from_pixel(
        8,
        8,
        image::Rgba([40, 80, 120, 255]),
    ));
    let frame = SceneFrame {
        layers: vec![layer],
        camera: CameraState::default(),
        output_size: (32, 32),
        frame_index: 0,
    };

    let cpu_img = cpu_container
        .rasterizer_protocol
        .rasterize(&frame)
        .expect("CPU rasterize");
    assert_eq!(cpu_img.dimensions(), (32, 32));

    let gpu_adapter = CapabilitiesRasterizerAdapter::new();
    let gpu_img = psd_compositor::contract_compositor_protocol::IRasterizerProtocol::rasterize(
        &gpu_adapter,
        &frame,
    )
    .expect("GPU adapter rasterize");
    assert_eq!(gpu_img.dimensions(), (32, 32));

    let resp = cpu_container
        .aggregate()
        .execute(RendererRequestVO {
            operation: RendererOperationVO::Cancel,
            ..Default::default()
        })
        .expect("Cancel should succeed");
    assert!(!resp.active);
}
