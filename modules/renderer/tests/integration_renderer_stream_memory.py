"""RENDER-03 evidence: memory stays flat across a multi-thousand-frame stream.

WP-05 item 5.2. The streaming loop in ``RendererOrchestrator`` must hand one
rasterized frame to FFmpeg at a time instead of accumulating the output. The
rasterizer backend is a constant solid-colour image so the measurement covers
the stream and the encoder pipe, not scene complexity, and the smallest legal
frame size that still makes accumulation loud is used: 2000 frames of 256x256
RGBA is ~512 MB if anything ever buffered them, against a 64 MB peak-resident
budget.
"""

from __future__ import annotations

import resource
import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest
from PIL import Image

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    CameraState,
    SceneFrame,
    Vector3,
)
from modules.renderer.src.agent_renderer_orchestrator import RendererOrchestrator
from modules.renderer.src.capabilities_frame_rasterizer import (
    CapabilitiesFrameRasterizer,
)
from modules.renderer.src.capabilities_renderer_runner import RendererCapability
from modules.renderer.src.capabilities_video_encoder import CapabilitiesVideoEncoder
from modules.renderer.src.contract_renderer_aggregate import (
    RendererDependencies,
)
from modules.renderer.src.taxonomy_renderer_vo import (
    RenderBackendKind,
    RenderContextVO,
    RenderDeviceConfigVO,
    RenderSessionVO,
)
from modules.shared.src.taxonomy_pipeline_state_vo import PsdToMp4Config

STREAM_FRAMES = 2000
FRAME_SIZE = (256, 256)
_SAMPLE_EVERY = 250
# Headroom for the interpreter, Pillow, and FFmpeg pipe buffers; accumulating
# the stream itself would add hundreds of times this.
_PEAK_GROWTH_BUDGET_KB = 64 * 1024


class _StubRenderContext:
    """CPU session stub: this test measures the stream, not the GPU session."""

    def probe_backend(self) -> RenderBackendKind:
        return RenderBackendKind.CPU

    def acquire_session(self, config: RenderDeviceConfigVO) -> RenderSessionVO:
        return RenderSessionVO(
            context=RenderContextVO(
                backend=RenderBackendKind.CPU,
                width=config.width,
                height=config.height,
            )
        )

    def release_session(self) -> None:
        return None


class _StubSurfaceManager:
    def release(self) -> None:
        return None


def _scene(frame_index: int) -> SceneFrame:
    return SceneFrame(
        layers=(),
        camera=CameraState(
            position=Vector3(0.0, 0.0, 10.0),
            target=Vector3(),
        ),
        output_size=FRAME_SIZE,
        frame_index=frame_index,
    )


def _solid_frame(_scene_frame: SceneFrame) -> Image.Image:
    return Image.new("RGBA", FRAME_SIZE, (12, 34, 56, 255))


def _orchestrator() -> RendererOrchestrator:
    deps = RendererDependencies(
        render_context=_StubRenderContext(),
        surface_manager=_StubSurfaceManager(),
        frame_rasterizer=CapabilitiesFrameRasterizer(render_fn=_solid_frame),
        video_encoder=CapabilitiesVideoEncoder(),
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


def _peak_resident_kb() -> int:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss


@pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="FFmpeg binary not on PATH")
def test_streaming_two_thousand_frames_keeps_memory_flat(tmp_path: Path) -> None:
    """RENDER-03: peak resident size stays bounded across 2000 streamed frames."""
    peaks: list[int] = []

    def frames() -> Iterator[SceneFrame]:
        for index in range(STREAM_FRAMES):
            if index % _SAMPLE_EVERY == 0:
                peaks.append(_peak_resident_kb())
            yield _scene(index)

    orchestrator = _orchestrator()
    output_path = tmp_path / "stream.mp4"

    result = orchestrator.render_video(
        frames=frames(),
        total_frames=STREAM_FRAMES,
        fps=30.0,
        output_path=output_path,
        config=PsdToMp4Config(
            width=FRAME_SIZE[0], height=FRAME_SIZE[1], crf=30, preset="ultrafast"
        ),
    )

    assert len(peaks) == STREAM_FRAMES // _SAMPLE_EVERY
    assert peaks[0] > 0
    growth = max(peaks[1:] + [_peak_resident_kb()]) - peaks[0]
    assert growth <= _PEAK_GROWTH_BUDGET_KB, f"peak RSS grew {growth} KB: {peaks}"
    assert result.total_frames == STREAM_FRAMES
    assert output_path.is_file() and output_path.stat().st_size > 0
