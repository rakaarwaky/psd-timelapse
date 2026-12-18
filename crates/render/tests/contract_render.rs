//! Contract tests verifying all Render protocols and cross-crate seams (§5).

use std::sync::Arc;

use psd_compositor::contract_compositor_protocol::{IRasterizerProtocol, ISurfaceDigestProtocol};
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind,
};
use psd_render::{
    CapabilitiesFrameRasterizer, CapabilitiesRasterizerAdapter, CapabilitiesRenderContext,
    CapabilitiesRendererRunner, CapabilitiesSurfaceDigest, CapabilitiesSurfaceManager,
    CapabilitiesVideoEncoder, IFrameRasterizerProtocol, IRenderContextProtocol, IRendererProtocol,
    ISurfaceManagerProtocol, IVideoEncoderProtocol, RenderContainer, RendererAggregate,
    RendererOperationVO, RendererRequestVO,
};

#[test]
fn contract_all_render_protocols_have_concrete_implementations() {
    let ctx: Arc<dyn IRenderContextProtocol> = Arc::new(CapabilitiesRenderContext::default());
    let sm: Arc<dyn ISurfaceManagerProtocol> = Arc::new(CapabilitiesSurfaceManager::default());
    let fr: Arc<dyn IFrameRasterizerProtocol> = Arc::new(CapabilitiesFrameRasterizer::default());
    let ve: Arc<dyn IVideoEncoderProtocol> = Arc::new(CapabilitiesVideoEncoder::default());
    let runner: Arc<dyn IRendererProtocol> = Arc::new(CapabilitiesRendererRunner::new(
        ctx.clone(),
        sm.clone(),
        fr.clone(),
        ve.clone(),
    ));

    assert!(!runner.active());
    let _ = ctx.probe_backend();
    let _ = ve.frame_count();
    sm.release();
    fr.release();
}

#[test]
fn contract_compositor_seams_implemented_by_render() {
    let adapter: Arc<dyn IRasterizerProtocol> = Arc::new(CapabilitiesRasterizerAdapter::new());
    let digest: Arc<dyn ISurfaceDigestProtocol> = Arc::new(CapabilitiesSurfaceDigest::new());
    digest.invalidate_digest_cache();

    let container = RenderContainer::new("ffmpeg", Some("cpu"));
    let agg: Arc<dyn RendererAggregate> = container.aggregate();
    let resp = agg
        .execute(RendererRequestVO {
            operation: RendererOperationVO::GetActive,
            ..Default::default()
        })
        .expect("GetActive should succeed");
    assert!(!resp.active);
    let mut layer =
        SceneLayer::new("c_layer", "Contract", SceneLayerKind::Design, "").expect("layer");
    layer.image_data = Some(image::RgbaImage::from_pixel(
        8,
        8,
        image::Rgba([255, 128, 64, 255]),
    ));
    let frame = SceneFrame {
        layers: vec![layer],
        camera: CameraState::default(),
        output_size: (16, 16),
        frame_index: 0,
    };

    let out_direct = adapter.rasterize(&frame).expect("adapter rasterize");
    assert_eq!(out_direct.dimensions(), (16, 16));
    let sm = CapabilitiesSurfaceManager::default();
    let out_resolved = adapter
        .rasterize_with_resolver(&frame, Some(&sm))
        .expect("adapter rasterize_with_resolver");
    assert_eq!(out_resolved.dimensions(), (16, 16));
}
