"""Regression: EGL context is thread-bound, so the probe/init on the
constructing (main) thread must release it before the render worker thread
binds it. This test locks down the exact cross-thread handoff that regressed
into EGL_BAD_ACCESS in P0/CRITICAL issue t_2bfab5bc.
"""

import os
import threading

import pytest
from OpenGL.error import Error as _GLError

from modules.renderer.src.root_renderer_container import RendererContainer
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    SceneFrame,
)
from modules.shared.src.renderer.utility_gpu_rasterizer import init_pipeline, release

pytestmark = pytest.mark.skipif(
    os.environ.get("PSD_RASTER_BACKEND", "").strip().lower() == "cpu",
    reason="GPU rasterizer thread affinity is meaningless when the CPU "
    "backend is forced (PSD_RASTER_BACKEND=cpu, e.g. CI)",
)


@pytest.fixture(autouse=True)
def _reset_pipeline() -> object:
    release()
    yield
    release()


def _scene() -> SceneFrame:
    return SceneFrame(
        layers=(),
        camera=CameraState(),
        output_size=(320, 240),
        frame_index=0,
    )


def _render_ok(fn) -> tuple[bool, tuple[int, int] | str]:
    """Render one frame; return (ok, size-or-error-message)."""
    try:
        image = fn(_scene())
        return True, image.size
    except (RuntimeError, OSError, ValueError, _GLError) as exc:
        return False, f"{type(exc).__name__}: {exc}"


def test_gpu_probe_on_main_renders_on_worker_thread() -> None:
    """Probe on main thread, render on worker thread: must not EGL_BAD_ACCESS."""
    container = RendererContainer(ffmpeg_path="ffmpeg")
    render_fn = container._frame_rasterizer._render_fn

    assert getattr(render_fn, "func", render_fn).__name__ == "render_frame"
    # render_frame no longer initializes the pipeline: acquiring a session at
    # the frame size is what a real run does, so emulate that here.
    assert init_pipeline(320, 240)

    result: list[tuple[bool, tuple[int, int] | str] | None] = [None]

    def worker() -> None:
        result[0] = _render_ok(render_fn)

    thread = threading.Thread(target=worker, name="render-worker", daemon=True)
    thread.start()
    thread.join(timeout=120)

    outcome = result[0]
    assert outcome is not None, "worker thread did not produce a result (timeout?)"
    ok, detail = outcome
    assert ok, f"worker render failed: {detail}"
    assert detail == (320, 240)


def test_gpu_render_skips_bind_when_already_current_on_thread() -> None:
    """Re-entrant render on the same thread rebinds no-ops and succeeds."""
    container = RendererContainer(ffmpeg_path="ffmpeg")
    render_fn = container._frame_rasterizer._render_fn

    assert init_pipeline(320, 240)

    ok, first_size = _render_ok(render_fn)
    assert ok
    assert first_size == (320, 240)

    # Same-thread second render must not re-bind or raise.
    ok, second_size = _render_ok(render_fn)
    assert ok
    assert second_size == (320, 240)
