"""A failed encode must leave the compositor reservation free (SYSTEM-05).

``CompositorOrchestrator.iter_frames`` holds the one-video reservation for the
whole stream and releases it in the generator's ``finally``, which only runs when
the stream is exhausted or closed. When an encoder dies mid-stream the generator
is left suspended and stays reachable from the traceback the failure handler
holds, so the reservation outlives the run: every later render on the same
process is refused with ``A compositor pipeline already processes one video``.
``CapabilitiesSystemPipeline.render`` closes the stream it built, which is the
release these tests pin.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.compositor.taxonomy_compositor_error import RunReservationError
from modules.shared.src.renderer.taxonomy_renderer_vo import RenderResultVO
from modules.shared.src.system.taxonomy_system_vo import RenderRequestVO
from modules.system.src.capabilities_system_pipeline import CapabilitiesSystemPipeline

_TOTAL_FRAMES = 6
_PULLS_BEFORE_FAILURE = 2


class _ReservingCompositor:
    """Mirrors the real agent: one reservation, held inside the stream."""

    def __init__(self) -> None:
        self.holders = 0
        self.streams = 0

    @property
    def active(self) -> bool:
        return self.holders > 0

    def set_progress_callback(self, callback: object) -> None:
        return None

    def prepare_scene(self, psd_path: Path, work_dir: Path) -> SimpleNamespace:
        return _scene()

    def iter_frames(self, scene: SimpleNamespace) -> Iterator[int]:
        if self.holders:
            raise RunReservationError(
                "A compositor pipeline already processes one video"
            )
        self.streams += 1
        self.holders += 1
        try:
            yield from range(scene.total_frames)
        finally:
            self.holders -= 1

    def cancel(self) -> None:
        return None


class _StreamingRenderer:
    """Pulls frames like an encoder, then either finishes or dies mid-stream.

    The failure is raised in the renderer's own frame, never inside the stream,
    which is what leaves the compositor generator suspended.
    """

    def __init__(self, pulls: int | None) -> None:
        self._pulls = pulls
        self.active = False
        self.pulled = 0

    def set_progress_callback(self, callback: object) -> None:
        return None

    def cancel(self) -> None:
        return None

    def render_video(
        self,
        frames: Iterator[int],
        total_frames: int,
        fps: float,
        output_path: Path,
        config: object = None,
        progress_callback: object = None,
    ) -> RenderResultVO:
        del total_frames, fps, config, progress_callback
        self.active = True
        try:
            for _index in frames:
                self.pulled += 1
                if self._pulls is not None and self.pulled >= self._pulls:
                    raise RuntimeError("encoder died mid-stream")
        finally:
            self.active = False
        return RenderResultVO(
            video_path=output_path, total_frames=self.pulled, fps=30.0
        )


def _scene() -> SimpleNamespace:
    return SimpleNamespace(
        output_size=(1080, 1920),
        total_frames=_TOTAL_FRAMES,
        fps=30.0,
        scripting_manifest_path=Path("/nonexistent/scripting.json"),
        animator_manifest_path=Path("/nonexistent/animator.json"),
    )


def _request() -> RenderRequestVO:
    return RenderRequestVO(
        input_path=PsdFilePathVO(value="/nonexistent/doc.psd"),
        output_path=FilePath(value="/nonexistent/out.mp4"),
        workspace_path=FilePath(value="/nonexistent/work"),
    )


def _render(pipeline: CapabilitiesSystemPipeline) -> None:
    pipeline.render(SimpleNamespace(value="run-1"), _request(), lambda progress: None)


def _fail_and_hold(pipeline: CapabilitiesSystemPipeline) -> list[BaseException]:
    """Fail one render and keep the exception, the way an ``except`` binding does.

    The live handler reads ``except Exception as exc: self._finish_failed(..., exc)``,
    so the traceback — and the suspended compositor stream reachable from it —
    stays alive while the failure is recorded. Dropping the exception instead lets
    collection release the reservation, and the test passes with or without the fix.
    """
    held: list[BaseException] = []
    try:
        _render(pipeline)
    except RuntimeError as error:
        held.append(error)
    return held


def test_mid_stream_encode_failure_releases_the_reservation() -> None:
    compositor = _ReservingCompositor()
    pipeline = CapabilitiesSystemPipeline(
        compositor, _StreamingRenderer(_PULLS_BEFORE_FAILURE)
    )

    held = _fail_and_hold(pipeline)

    assert [type(error) for error in held] == [RuntimeError]
    assert compositor.active is False


def test_render_after_a_failed_encode_is_not_refused() -> None:
    """The live symptom: run two on the same process hit the held reservation."""
    compositor = _ReservingCompositor()
    pipeline = CapabilitiesSystemPipeline(
        compositor, _StreamingRenderer(_PULLS_BEFORE_FAILURE)
    )
    held = _fail_and_hold(pipeline)

    healthy = _StreamingRenderer(None)
    _render(CapabilitiesSystemPipeline(compositor, healthy))

    assert held[0].args[0] == "encoder died mid-stream"
    assert compositor.streams == 2
    assert compositor.active is False
    assert healthy.pulled == _TOTAL_FRAMES


def test_successful_render_still_drains_the_whole_stream() -> None:
    compositor = _ReservingCompositor()
    renderer = _StreamingRenderer(None)
    pipeline = CapabilitiesSystemPipeline(compositor, renderer)

    _render(pipeline)

    assert renderer.pulled == _TOTAL_FRAMES
    assert compositor.active is False
