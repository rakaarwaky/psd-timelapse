import logging

import pytest

from modules.renderer.src import root_renderer_container, utility_gpu_rasterizer
from modules.renderer.src.capabilities_render_context import (
    CapabilitiesRenderContext,
)
from modules.renderer.src.contract_frame_rasterizer_protocol import (
    IFrameRasterizerProtocol,
)
from modules.renderer.src.contract_render_context_protocol import (
    IRenderContextProtocol,
)
from modules.renderer.src.contract_renderer_aggregate import (
    RendererAggregate,
)
from modules.renderer.src.contract_surface_manager_protocol import (
    ISurfaceManagerProtocol,
)
from modules.renderer.src.contract_video_encoder_protocol import (
    IVideoEncoderProtocol,
)
from modules.renderer.src.root_renderer_container import (
    RendererContainer,
    build_renderer_feature,
)
from modules.renderer.src.taxonomy_renderer_vo import (
    RenderBackendKind,
    RenderDeviceConfigVO,
)


def test_root_dependencies_are_assignable_to_declared_contracts() -> None:
    """Ensure root-resolved implementations satisfy every injected contract."""
    container = RendererContainer()
    render_context: IRenderContextProtocol = container.render_context
    surface_manager: ISurfaceManagerProtocol = container.surface_manager
    frame_rasterizer: IFrameRasterizerProtocol = container.frame_rasterizer
    video_encoder: IVideoEncoderProtocol = container.video_encoder

    assert all((render_context, surface_manager, frame_rasterizer, video_encoder))


def test_cli_composition_root_resolves_all_injected_dependencies() -> None:
    """Boot the production root and verify every declared dependency boundary."""
    container = RendererContainer()

    assert isinstance(container.orchestrator, RendererAggregate)
    assert isinstance(container.render_context, IRenderContextProtocol)
    assert isinstance(container.surface_manager, ISurfaceManagerProtocol)
    assert isinstance(container.frame_rasterizer, IFrameRasterizerProtocol)
    assert isinstance(container.video_encoder, IVideoEncoderProtocol)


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


@pytest.mark.parametrize("override", ["cpu", "CPU", "  cpu  "])
def test_explicit_cpu_backend_skips_gpu_probe(
    monkeypatch: pytest.MonkeyPatch,
    override: str,
) -> None:
    """An explicit raster_backend='cpu' (from --cpu) skips the EGL probe."""
    probes: list[tuple[int, int]] = []

    def _spy_init_pipeline(width: int, height: int) -> bool:
        probes.append((width, height))
        return True

    monkeypatch.delenv("PSD_RASTER_BACKEND", raising=False)
    monkeypatch.setattr(utility_gpu_rasterizer, "init_pipeline", _spy_init_pipeline)
    container = RendererContainer(raster_backend=override)

    assert probes == []
    assert "render_scene_software" in repr(container.frame_rasterizer)


def test_explicit_gpu_backend_fails_without_pyopengl(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """--gpu must fail loudly when the GPU rasterizer is unavailable."""
    monkeypatch.delenv("PSD_RASTER_BACKEND", raising=False)
    monkeypatch.setattr(root_renderer_container, "_gpu_render_frame", None)
    monkeypatch.setattr(root_renderer_container, "_gpu_release", None)
    monkeypatch.setattr(root_renderer_container, "_gpu_render_batch", None)
    monkeypatch.setattr(root_renderer_container, "_gpu_render_batch_np", None)
    monkeypatch.setattr(root_renderer_container, "_gpu_render_interp", None)
    monkeypatch.setattr(root_renderer_container, "_gpu_render_batch_accumulated", None)

    with pytest.raises(RuntimeError, match="GPU rasterizer requested"):
        RendererContainer(raster_backend="gpu")


def test_explicit_gpu_backend_requires_gpu_probe_result(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """--gpu must fail when the probe degrades to CPU, never fall back."""

    class _CpuProbeContext(CapabilitiesRenderContext):
        def probe_backend(self) -> RenderBackendKind:
            return RenderBackendKind.CPU

    monkeypatch.delenv("PSD_RASTER_BACKEND", raising=False)
    monkeypatch.setattr(
        root_renderer_container,
        "CapabilitiesRenderContext",
        _CpuProbeContext,
    )

    with pytest.raises(RuntimeError, match="GPU rasterizer requested"):
        RendererContainer(raster_backend="gpu")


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
    assert any("CPU software rasterizer" in record.getMessage() for record in warnings)
    assert "render_scene_software" in repr(container.frame_rasterizer)


@pytest.mark.skipif(
    root_renderer_container._gpu_render_frame is None,
    reason="EGL rasterizer module unavailable; wiring cannot probe the GPU",
)
@pytest.mark.parametrize("configured_size", [(1080, 1920), (640, 480)])
def test_wiring_probes_gpu_pipeline_exactly_once(
    monkeypatch: pytest.MonkeyPatch,
    configured_size: tuple[int, int],
) -> None:
    """Backend resolution must initialize the EGL pipeline exactly once.

    The container used to call ``init_pipeline(320, 240)`` while the render
    context probed again at the configured output size, so one run could
    initialize the process-global pipeline twice, the second init discarding
    the first. Resolution now lives in the render context (FRD-001) and the
    container only consumes its single answer, whatever size is configured.
    """
    probes: list[tuple[int, int]] = []

    def _spy_init_pipeline(width: int, height: int) -> bool:
        probes.append((width, height))
        return True

    def _configured_context() -> CapabilitiesRenderContext:
        return CapabilitiesRenderContext(
            RenderDeviceConfigVO(width=configured_size[0], height=configured_size[1])
        )

    monkeypatch.setenv("PSD_RASTER_BACKEND", "")
    monkeypatch.setattr(
        root_renderer_container, "CapabilitiesRenderContext", _configured_context
    )
    monkeypatch.setattr(utility_gpu_rasterizer, "init_pipeline", _spy_init_pipeline)

    container = build_renderer_feature()

    assert probes == [configured_size], (
        f"expected exactly one pipeline probe at {configured_size}, got {probes}"
    )
    assert "render_frame" in repr(container["capabilities"]["frame_rasterizer"])
