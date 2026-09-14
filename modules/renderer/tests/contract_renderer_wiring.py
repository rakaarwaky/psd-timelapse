import logging

import pytest

from modules.renderer.src import utility_gpu_rasterizer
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

@pytest.mark.parametrize("override", ["cpu", "CPU", "  Cpu  "])
def test_cpu_backend_override_skips_gpu_probe(
    monkeypatch: pytest.MonkeyPatch,
    override: str,
) -> None:
    """Ensure PSD_RASTER_BACKEND=cpu never touches the EGL pipeline probe."""
    probes: list[tuple[int, int]] = []

    def _spy_init_pipeline(width: int, height: int) -> bool:
        probes.append((width, height))
        return True

    monkeypatch.setenv("PSD_RASTER_BACKEND", override)
    monkeypatch.setattr(utility_gpu_rasterizer, "init_pipeline", _spy_init_pipeline)
    container = RendererContainer()

    assert probes == []
    assert "render_scene_software" in repr(container.frame_rasterizer)

def test_backend_fallback_is_logged(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """Ensure a failed GPU probe degrades loudly to the CPU rasterizer."""
    monkeypatch.setenv("PSD_RASTER_BACKEND", "")
    monkeypatch.setattr(utility_gpu_rasterizer, "init_pipeline", lambda *_a: False)

    with caplog.at_level(
        logging.WARNING, logger="modules.renderer.src.root_renderer_container"
    ):
        container = RendererContainer()

    warnings = [
        record for record in caplog.records if record.levelno == logging.WARNING
    ]
    assert any(
        "CPU software rasterizer" in record.getMessage() for record in warnings
    )
    assert "render_scene_software" in repr(container.frame_rasterizer)
