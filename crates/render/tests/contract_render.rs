//! Contract tests verifying all Render protocols and cross-crate seams (§5).

use std::sync::Arc;

use psd_compositor::contract_compositor_protocol::{IRasterizerProtocol, ISurfaceDigestProtocol};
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
    let _ = adapter;
}
