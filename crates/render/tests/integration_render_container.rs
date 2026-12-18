//! Integration tests for `RenderContainer`, `CapabilitiesSurfaceManager`, and `RendererOrchestrator`.

use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind,
};
use psd_render::{
    CapabilitiesRasterizerAdapter, CapabilitiesRenderContext, CapabilitiesSurfaceManager,
    IRenderContextProtocol, ISurfaceManagerProtocol, RenderBackendKind, RenderContainer,
    RenderDeviceConfigVO, RendererOperationVO, RendererRequestVO, blank_texture,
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

    // Oversized texture bomb guard: header declaring 9000x9000 (> MAX_TEXTURE_PIXELS)
    // must return blank_texture() without populating the cache.
    let dir = tempfile::tempdir().expect("tempdir");
    let bomb_png = dir.path().join("bomb.png");
    let mut header = Vec::new();
    header.extend_from_slice(&[137, 80, 78, 71, 13, 10, 26, 10]); // PNG signature
    header.extend_from_slice(&13u32.to_be_bytes()); // IHDR length
    header.extend_from_slice(b"IHDR");
    header.extend_from_slice(&9000u32.to_be_bytes());
    header.extend_from_slice(&9000u32.to_be_bytes());
    header.extend_from_slice(&[8, 6, 0, 0, 0]); // 8-bit RGBA
    header.extend_from_slice(&[0, 0, 0, 0]); // CRC placeholder
    std::fs::write(&bomb_png, &header).expect("write bomb png header");

    let oversized = SceneLayer::new(
        "bomb",
        "Bomb",
        SceneLayerKind::Design,
        bomb_png.to_string_lossy().as_ref(),
    )
    .expect("bomb layer");
    let resolved_bomb = sm.resolve_layer_image(&oversized);
    assert_eq!(resolved_bomb, blank_texture());
    assert_eq!(sm.cache_stats(), (0, 0));

    // Missing texture_path must also fall back to blank_texture() without caching.
    let missing = SceneLayer::new(
        "missing",
        "Missing",
        SceneLayerKind::Design,
        dir.path()
            .join("does_not_exist.png")
            .to_string_lossy()
            .as_ref(),
    )
    .expect("missing layer");
    let resolved_missing = sm.resolve_layer_image(&missing);
    assert_eq!(resolved_missing, blank_texture());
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

    let center_cpu = cpu_img.get_pixel(16, 16);
    let center_gpu = gpu_img.get_pixel(16, 16);
    assert!(
        center_cpu[3] > 0 && center_gpu[3] > 0,
        "center pixel should be non-transparent: cpu={center_cpu:?}, gpu={center_gpu:?}"
    );
    let max_diff = cpu_img
        .as_raw()
        .iter()
        .zip(gpu_img.as_raw().iter())
        .map(|(a, b)| a.abs_diff(*b))
        .max()
        .unwrap_or(0);
    assert!(
        max_diff <= 2,
        "CPU and GPU rasterizer pixel diff {max_diff} exceeded tolerance"
    );

    let resp = cpu_container
        .aggregate()
        .execute(RendererRequestVO {
            operation: RendererOperationVO::Cancel,
            ..Default::default()
        })
        .expect("Cancel should succeed");
    assert!(!resp.active);
}
