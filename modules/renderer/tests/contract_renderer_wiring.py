from modules.renderer.src.root_renderer_container import RendererContainer
from modules.shared.src.renderer.contract_frame_rasterizer_protocol import (
    FrameRasterizerProtocol,
)
from modules.shared.src.renderer.contract_render_context_protocol import (
    RenderContextProtocol,
)
from modules.shared.src.renderer.contract_renderer_aggregate import (
    RendererAggregate,
)
from modules.shared.src.renderer.contract_surface_manager_protocol import (
    SurfaceManagerProtocol,
)
from modules.shared.src.renderer.contract_video_encoder_protocol import (
    VideoEncoderProtocol,
)


def test_root_dependencies_are_assignable_to_declared_contracts() -> None:
    """Ensure root-resolved implementations satisfy every injected contract."""
    container = RendererContainer()
    render_context: RenderContextProtocol = container.render_context
    surface_manager: SurfaceManagerProtocol = container.surface_manager
    frame_rasterizer: FrameRasterizerProtocol = container.frame_rasterizer
    video_encoder: VideoEncoderProtocol = container.video_encoder

    assert all((render_context, surface_manager, frame_rasterizer, video_encoder))


def test_cli_composition_root_resolves_all_injected_dependencies() -> None:
    """Boot the production root and verify every declared dependency boundary."""
    container = RendererContainer()

    assert isinstance(container.orchestrator, RendererAggregate)
    assert isinstance(container.render_context, RenderContextProtocol)
    assert isinstance(container.surface_manager, SurfaceManagerProtocol)
    assert isinstance(container.frame_rasterizer, FrameRasterizerProtocol)
    assert isinstance(container.video_encoder, VideoEncoderProtocol)
