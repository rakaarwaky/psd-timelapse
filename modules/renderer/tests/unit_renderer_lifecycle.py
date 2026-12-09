from __future__ import annotations

import asyncio
import logging
from collections.abc import Iterator, Sequence
from pathlib import Path

import pytest
from PIL import Image

from modules.renderer.src import utility_gpu_rasterizer
from modules.renderer.src.agent_renderer_orchestrator import RendererOrchestrator
from modules.renderer.src.capabilities_frame_rasterizer import (
    CapabilitiesFrameRasterizer,
)
from modules.renderer.src.capabilities_render_context import CapabilitiesRenderContext
from modules.renderer.src.capabilities_renderer_runner import RendererCapability
from modules.renderer.src.capabilities_video_encoder import CapabilitiesVideoEncoder
from modules.shared.src.common.taxonomy_common_vo import FrameCount
from modules.shared.src.common.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.contract_renderer_aggregate import (
    RendererDependencies,
)
from modules.shared.src.taxonomy_compositor_scene_vo import (
    CameraState,
    SceneFrame,
    Vector3,
)
from modules.shared.src.taxonomy_renderer_error import RendererError
from modules.shared.src.taxonomy_renderer_vo import (
    FrameBufferBytesVO,
    RenderBackendKind,
    RenderContextVO,
    RenderDeviceConfigVO,
    RenderSessionVO,
)


class _FakeProcess:
    def __init__(self) -> None:
        self.killed = False
        self.waited = False

    def kill(self) -> None:
        self.killed = True

    async def wait(self) -> int:
        self.waited = True
        return 0


def _scene() -> SceneFrame:
    return SceneFrame(
        layers=(),
        camera=CameraState(
            position=Vector3(0.0, 0.0, 10.0),
            target=Vector3(),
        ),
        output_size=(16, 16),
        frame_index=0,
    )


def test_rasterize_releases_backend_when_render_fails() -> None:
    released: list[bool] = []

    def _fail_render(_scene_frame: SceneFrame) -> Image.Image:
        raise RuntimeError("shader compilation failed")

    capability = CapabilitiesFrameRasterizer(
        render_fn=_fail_render, release_fn=lambda: released.append(True)
    )

    with pytest.raises(RuntimeError, match="shader compilation failed"):
        try:
            capability.rasterize(_scene())
        finally:
            capability.release()

    assert released == [True]


def test_rasterize_release_invokes_injected_release_fn() -> None:
    released: list[bool] = []

    def _noop_render(_scene_frame: SceneFrame) -> Image.Image:
        return Image.new("RGBA", (16, 16))

    capability = CapabilitiesFrameRasterizer(
        render_fn=_noop_render,
        release_fn=lambda: released.append(True),
    )

    capability.release()

    assert released == [True]


def test_cancel_kills_and_waits_for_ffmpeg_process() -> None:
    capability = CapabilitiesVideoEncoder()
    process = _FakeProcess()
    loop = asyncio.new_event_loop()
    capability._process = process
    capability._loop = loop
    capability._output_path = ""
    capability._frame_count = 4
    capability._fps = 30
    capability._size = (16, 16)
    capability._codec = "libx264"
    capability._target_frame_count = None
    capability._progress_callback = None

    capability.cancel()

    assert process.killed is True
    assert process.waited is True
    assert loop.is_closed() is True
    assert capability._process is None
    assert capability._frame_count == 0


class _FakeRenderContext:
    def __init__(self) -> None:
        self.acquire_calls = 0
        self.release_calls = 0

    def probe_backend(self) -> RenderBackendKind:
        return RenderBackendKind.CPU

    def acquire_session(self, config: RenderDeviceConfigVO) -> RenderSessionVO:
        self.acquire_calls += 1
        return RenderSessionVO(
            context=RenderContextVO(
                backend=RenderBackendKind.CPU,
                width=config.width,
                height=config.height,
            )
        )

    def release_session(self) -> None:
        self.release_calls += 1


class _FakeSurfaceManager:
    def __init__(self) -> None:
        self.release_calls = 0

    def rasterize_batch(
        self, scene_frames: Sequence[SceneFrame]
    ) -> list[FrameBufferBytesVO]:
        return [self.rasterize(sf) for sf in scene_frames]

    def release(self) -> None:
        self.release_calls += 1


class _FakeRasterizer:
    def __init__(
        self,
        *,
        rasterize_error: str | None = None,
        release_error: str | None = None,
    ) -> None:
        self.rasterize_calls = 0
        self.release_calls = 0
        self._rasterize_error = rasterize_error
        self._release_error = release_error

    def rasterize(self, scene_frame: SceneFrame) -> FrameBufferBytesVO:
        self.rasterize_calls += 1
        if self._rasterize_error is not None:
            raise RuntimeError(self._rasterize_error)
        width, height = scene_frame.output_size
        return FrameBufferBytesVO(
            data=b"\x00" * (width * height * 4),
            width=width,
            height=height,
            frame_index=scene_frame.frame_index,
        )

    def release(self) -> None:
        self.release_calls += 1
        if self._release_error is not None:
            raise RuntimeError(self._release_error)

    def rasterize_batch(
        self, scene_frames: Sequence[SceneFrame]
    ) -> list[FrameBufferBytesVO]:
        return [self.rasterize(sf) for sf in scene_frames]


class _SpyEncoder:
    def __init__(self) -> None:
        self.started: list[object] = []
        self.frame_calls = 0
        self.save_calls = 0
        self.cancel_calls = 0
        self._cancel_raises = False

    def start_recording(self, request: object) -> None:
        self.started.append(request)

    def add_frame(self, raw_bytes: bytes) -> None:
        self.frame_calls += 1

    def save(self) -> object:
        self.save_calls += 1
        raise AssertionError("save() is not expected in these scenarios")

    def cancel(self) -> None:
        if self._cancel_raises:
            raise RuntimeError("cancel blew up")
        self.cancel_calls += 1

    def get_progress(self) -> dict[str, object]:
        return {}

    @property
    def frame_count(self) -> FrameCount:
        return FrameCount(value=self.frame_calls)


def _orchestrator(
    encoder: _SpyEncoder,
    rasterizer: _FakeRasterizer | None = None,
    surface_manager: _FakeSurfaceManager | None = None,
    render_context: _FakeRenderContext | None = None,
) -> RendererOrchestrator:
    deps = RendererDependencies(
        render_context=render_context or _FakeRenderContext(),
        surface_manager=surface_manager or _FakeSurfaceManager(),
        frame_rasterizer=rasterizer or _FakeRasterizer(),
        video_encoder=encoder,
    )
    capability = RendererCapability(
        render_context=deps.render_context,
        surface_manager=deps.surface_manager,
        frame_rasterizer=deps.frame_rasterizer,
        video_encoder=deps.video_encoder,
    )
    return RendererOrchestrator(
        capability=capability,
        render_context=deps.render_context,
        surface_manager=deps.surface_manager,
        frame_rasterizer=deps.frame_rasterizer,
        video_encoder=deps.video_encoder,
    )


def test_cancel_before_run_is_cleared_when_next_run_is_acquired() -> None:
    orchestrator = _orchestrator(_SpyEncoder())
    cap = orchestrator._capability

    orchestrator.cancel()

    assert cap._state.cancel_event.is_set() is True
    cap._acquire_run()
    try:
        assert cap._state.cancel_event.is_set() is False
        assert orchestrator.active is True
    finally:
        cap._release_run()


def test_cancel_during_run_is_not_swallowed_by_reservation_reset(
    tmp_path: Path,
) -> None:
    encoder = _SpyEncoder()
    orchestrator = _orchestrator(encoder)
    stages: list[PipelineStage] = []

    def capture(progress: PipelineProgress) -> None:
        stages.append(progress.stage)

    def frames() -> Iterator[SceneFrame]:
        yield _scene()
        orchestrator.cancel()
        yield _scene()

    with pytest.raises(PipelineCancelledError):
        orchestrator.render_video(
            frames(), 2, 30.0, tmp_path / "output.mp4", None, capture
        )

    assert encoder.started != []
    assert encoder.cancel_calls >= 1
    assert PipelineStage.CANCELLED in stages
    assert PipelineStage.COMPLETED not in stages
    assert orchestrator.active is False


def test_failing_progress_callback_does_not_mask_pipeline_error(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """A raising progress callback in _fail_render does not replace the original error."""
    encoder = _SpyEncoder()
    rasterizer = _FakeRasterizer(rasterize_error="rasterization blew up")
    orchestrator = _orchestrator(encoder, rasterizer)
    stages: list[PipelineStage] = []

    def capture(progress: PipelineProgress) -> None:
        stages.append(progress.stage)
        raise RuntimeError("callback exploded")

    with (
        caplog.at_level(
            logging.WARNING, logger="modules.renderer.src.agent_renderer_orchestrator"
        ),
        pytest.raises(RuntimeError, match="rasterization blew up"),
    ):
        orchestrator.render_video(
            iter([_scene()]), 1, 30.0, tmp_path / "output.mp4", None, capture
        )

    assert orchestrator.active is False
    assert any(
        record.levelno == logging.WARNING
        and "progress callback raised" in record.getMessage()
        for record in caplog.records
    )


def test_encoder_cancel_exception_does_not_mask_original_error(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    """encoder.cancel() raising inside _run_encoding_loop does not mask the original error."""
    encoder = _SpyEncoder()
    encoder._cancel_raises = True  # patch cancel to raise
    rasterizer = _FakeRasterizer(rasterize_error="stream exploded")
    orchestrator = _orchestrator(encoder, rasterizer)

    with (
        caplog.at_level(
            logging.WARNING, logger="modules.renderer.src.agent_renderer_orchestrator"
        ),
        pytest.raises(RuntimeError, match="stream exploded"),
    ):
        orchestrator.render_video(iter([_scene()]), 1, 30.0, tmp_path / "out.mp4")

    assert any(
        record.levelno == logging.WARNING
        and "encoder.cancel() raised during cleanup" in record.getMessage()
        for record in caplog.records
    )


def test_zero_total_frames_fails_before_encoder_spawn(tmp_path: Path) -> None:
    encoder = _SpyEncoder()
    orchestrator = _orchestrator(encoder)

    with pytest.raises(RendererError, match="total_frames must be positive"):
        orchestrator.render_video(iter([]), 0, 30.0, tmp_path / "output.mp4")

    assert encoder.started == []
    assert encoder.frame_calls == 0
    assert orchestrator.active is False


def test_short_stream_raises_renderer_error(tmp_path: Path) -> None:
    """A frame stream that yields fewer frames than total_frames fails loudly."""
    encoder = _SpyEncoder()
    orchestrator = _orchestrator(encoder)

    def frames() -> Iterator[SceneFrame]:
        yield _scene()  # yields 1 frame, but total_frames=3

    with pytest.raises(RendererError, match="yielded 1 of 3"):
        orchestrator.render_video(frames(), 3, 30.0, tmp_path / "output.mp4")

    assert encoder.started != []  # recording did start
    assert orchestrator.active is False


def test_fps_below_one_fails_before_encoder_spawn(tmp_path: Path) -> None:
    encoder = _SpyEncoder()
    orchestrator = _orchestrator(encoder)

    with pytest.raises(RendererError, match="must be >= 1"):
        orchestrator.render_video(iter([]), 10, 0.0, tmp_path / "output.mp4")

    assert encoder.started == []
    assert orchestrator.active is False


def test_failure_path_releases_every_resource_and_keeps_original_error(
    tmp_path: Path,
    caplog: pytest.LogCaptureFixture,
) -> None:
    encoder = _SpyEncoder()
    rasterizer = _FakeRasterizer(
        rasterize_error="rasterization blew up", release_error="release blew up"
    )
    surface_manager = _FakeSurfaceManager()
    render_context = _FakeRenderContext()
    orchestrator = _orchestrator(encoder, rasterizer, surface_manager, render_context)
    stages: list[PipelineStage] = []

    def capture(progress: PipelineProgress) -> None:
        stages.append(progress.stage)

    with (
        caplog.at_level(
            logging.WARNING, logger="modules.renderer.src.agent_renderer_orchestrator"
        ),
        pytest.raises(RuntimeError, match="rasterization blew up"),
    ):
        orchestrator.render_video(
            iter([_scene()]), 1, 30.0, tmp_path / "output.mp4", None, capture
        )

    assert rasterizer.release_calls == 1
    assert surface_manager.release_calls == 1
    assert render_context.release_calls == 1
    assert PipelineStage.FAILED in stages
    assert any(
        record.levelno == logging.WARNING
        and "release during failure path raised" in record.getMessage()
        for record in caplog.records
    )
    assert orchestrator.active is False


def test_gpu_probe_degrades_to_cpu_when_pipeline_raises_attribute_error(
    monkeypatch: pytest.MonkeyPatch,
    caplog: pytest.LogCaptureFixture,
) -> None:
    def _raise_attribute_error(*_args: object) -> bool:
        raise AttributeError("'NoneType' object has no attribute 'platform'")

    monkeypatch.setattr(utility_gpu_rasterizer, "init_pipeline", _raise_attribute_error)
    capability = CapabilitiesRenderContext(RenderDeviceConfigVO(width=16, height=16))

    with caplog.at_level(
        logging.WARNING,
        logger="modules.renderer.src.capabilities_render_context",
    ):
        assert capability._probe_gpu_pipeline() is False

    assert capability.probe_backend() is RenderBackendKind.CPU
    warnings = [
        record for record in caplog.records if record.levelno == logging.WARNING
    ]
    assert any(
        "GPU pipeline probe failed" in record.getMessage() for record in warnings
    )
    assert any(record.exc_info is not None for record in warnings)
