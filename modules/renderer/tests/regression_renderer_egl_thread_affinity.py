"""Regression tests for EGL context thread-affinity (EGL_BAD_ACCESS fix).

EGL contexts are thread-bound: a context made current on one thread cannot
be made current on another until it is first released. The GPU pipeline is
probed on the constructing (main) thread via ``init_pipeline``, but the
actual render runs on the ``SystemOrchestrator`` worker thread. Before the
fix, the probe left the context current on the main thread, so the first
``eglMakeCurrent`` on the worker thread raised ``EGLError(EGL_BAD_ACCESS)``.

The fix:
1. ``init_pipeline`` releases the context binding after compilation (line 249).
2. ``render_frame`` calls ``_bind_pipeline_current`` which checks the current
   thread's identity and only binds when the context is not already current on
   this thread.
3. ``_egl_make_current`` (used by all binding helpers) normalises PyOpenGL's
   ``EGLError`` into a ``False`` return instead of letting it escape.
4. ``unbind()`` is exported for the render context's probe; it delegates to
   ``_release_current_thread_binding`` for consistent bookkeeping.
5. ``SystemOrchestrator._execute`` catches a broad ``Exception`` to normalise
   any unexpected GL/EGL error into a clean FAILED record.
"""

from __future__ import annotations

import os
import threading
from unittest.mock import MagicMock, patch

import pytest

from modules.renderer.src.capabilities_render_context import (
    CapabilitiesRenderContext,
)
from modules.renderer.src.root_renderer_container import RendererContainer
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CameraState,
    SceneFrame,
    Vector3,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import (
    RenderBackendKind,
)
from modules.shared.src.renderer.utility_gpu_rasterizer import (
    _PIPELINE,
    _bind_pipeline_current,
    _egl_make_current,
    init_pipeline,
    release,
)
from modules.shared.src.system.contract_system_pipeline_protocol import (
    ISystemPipelineProtocol,
)
from modules.shared.src.system.taxonomy_system_vo import ToggleVO
from modules.system.src.agent_system_orchestrator import SystemOrchestrator


@pytest.fixture(autouse=True)
def _reset_pipeline_state() -> object:
    """Release the module-level EGL pipeline between tests.

    The tests exercise the thread-affinity behaviour of the shared module-level
    ``_PIPELINE`` state, so each test must start from a fresh, unbound
    pipeline.
    """
    release()
    _PIPELINE.bound_thread_id = None
    yield
    release()
    _PIPELINE.bound_thread_id = None


# ─── Unit tests for thread-safety helpers ──────────────────


@pytest.mark.skipif(
    CapabilitiesRenderContext().probe_backend() is not RenderBackendKind.GPU,
    reason="GPU/EGL not available on this host",
)
def test_init_pipeline_releases_thread_binding() -> None:
    """``init_pipeline`` must not leave the EGL context current on the
    initialising (probe) thread, so the render worker can bind it later."""
    width, height = 320, 240
    assert init_pipeline(width, height), "EGL pipeline should initialise"
    # After init_pipeline, the pipeline is initialised but the context should
    # NOT be bound to any thread.
    assert _PIPELINE.initialized is True
    assert _PIPELINE.bound_thread_id is None, (
        "init_pipeline must release the context from the initialising thread"
    )


@pytest.mark.skipif(
    CapabilitiesRenderContext().probe_backend() is not RenderBackendKind.GPU,
    reason="GPU/EGL not available on this host",
)
def test_bind_pipeline_current_is_idempotent_on_same_thread() -> None:
    """Calling ``_bind_pipeline_current`` twice on the same thread is a no-op
    (no ``EGL_BAD_ACCESS``) and the thread ID bookkeeping stays correct."""
    assert init_pipeline(320, 240)
    # First bind (should succeed)
    _bind_pipeline_current()
    tid = _PIPELINE.bound_thread_id
    assert tid == threading.get_ident()
    # Second bind (same thread - should be a no-op)
    _bind_pipeline_current()
    assert _PIPELINE.bound_thread_id == tid


@pytest.mark.skipif(
    CapabilitiesRenderContext().probe_backend() is not RenderBackendKind.GPU,
    reason="GPU/EGL not available on this host",
)
def test_release_and_rebind_on_worker_thread() -> None:
    """Probe on main thread, release binding, then render on a worker thread.

    This is the exact real-world scenario: ``RendererContainer.__init__``
    probes the GPU backend on the main thread, and ``SystemOrchestrator``
    spawns a worker thread that calls ``render_frame``.
    """
    # Probe on main thread (simulates RendererContainer.__init__)
    assert init_pipeline(320, 240)
    # init_pipeline already released the binding; verify it's None
    assert _PIPELINE.bound_thread_id is None

    # Now render on a worker thread
    worker_ok: list[bool] = []

    def _worker() -> None:
        try:
            _bind_pipeline_current()
            worker_ok.append(True)
        except Exception:
            worker_ok.append(False)
            raise

    t = threading.Thread(target=_worker, daemon=True, name="gpu-worker-test")
    t.start()
    t.join(timeout=60)
    assert worker_ok == [True], (
        f"Worker thread should bind the EGL context after probe release, "
        f"got {worker_ok}"
    )
    assert _PIPELINE.bound_thread_id != threading.get_ident(), (
        "After the worker binds, the bound_thread_id should be the worker's id"
    )


# ─── Unit tests for EGLError normalisation ─────────────────


def test_egl_make_current_returns_false_on_bare_eglerror() -> None:
    """``_egl_make_current`` must catch ``EGLError`` (which is ``Exception``
    but not ``RuntimeError``/``OSError``) and return ``False``.

    This is critical because the orchestrator's catch list before the fix
    did not include generic ``Exception``, so an escaping ``EGLError`` would
    print a raw thread traceback instead of a clean FAILED record.
    """
    from OpenGL.EGL import EGLError

    # Simulate PyOpenGL raising EGLError on eglMakeCurrent. MagicMock
    # handles the opaque EGL display/surface/context pointers safely.
    display = MagicMock()
    surface = MagicMock()
    ctx = MagicMock()

    with patch(
        "modules.shared.src.renderer.utility_gpu_rasterizer.eglMakeCurrent",
        side_effect=EGLError(
            err=0x305E,  # EGL_BAD_ACCESS
            baseOperation="eglMakeCurrent",
            result=0,
        ),
    ):
        assert _egl_make_current(display, surface, ctx) is False, (
            "EGLError should be caught and returned as False"
        )


# ─── Integration test: real probe + worker render ──────────


@pytest.mark.skipif(
    CapabilitiesRenderContext().probe_backend() is not RenderBackendKind.GPU,
    reason="GPU/EGL not available on this host",
)
def test_renderer_container_probe_then_worker_render_succeeds() -> None:
    """Full real-world scenario: ``RendererContainer`` is constructed on the
    main thread (probes GPU), then a worker thread renders a frame.

    This is the exact flow that was failing with ``EGL_BAD_ACCESS`` before
    the thread-affinity fix.
    """
    rc = RendererContainer(ffmpeg_path="ffmpeg")
    fn = rc._frame_rasterizer._render_fn
    assert callable(fn)
    # The frame below is 320x240 while the container probed at its configured
    # default size; acquire_session is what realigns the pipeline invariant.
    assert init_pipeline(320, 240)

    sf = SceneFrame(
        layers=(),
        camera=CameraState(
            position=Vector3(0.0, 0.0, 10.0),
            target=Vector3(),
        ),
        output_size=(320, 240),
        frame_index=0,
    )

    worker_ok: list[bool] = []

    def _worker() -> None:
        try:
            img = fn(sf)
            worker_ok.append(True)
            assert img.size == (320, 240)
        except Exception:
            worker_ok.append(False)
            raise

    t = threading.Thread(target=_worker, daemon=True, name="render-worker-test")
    t.start()
    t.join(timeout=120)
    assert worker_ok == [True], (
        f"Worker-thread render after main-thread probe must succeed "
        f"(EGL_BAD_ACCESS regression), got {worker_ok}"
    )


# ─── Orchestrator hardening test ───────────────────────────


def test_orchestrator_catches_broad_exception_via_clean_failed() -> None:
    """``SystemOrchestrator._execute`` should catch any ``Exception``
    (including ``EGLError``) and produce a clean FAILED record instead of
    letting a raw thread traceback escape.

    We test this by injecting a pipeline that raises an ``EGLError``-like
    exception (a plain ``Exception`` subclass that is not in the original
    catch tuple).
    """
    from collections.abc import Callable

    from modules.shared.src.common.taxonomy_common_vo import FilePath, Uuid
    from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
    from modules.shared.src.common.taxonomy_pipeline_state_vo import (
        PipelineProgress,
        PipelineStage,
    )
    from modules.shared.src.system.taxonomy_system_vo import (
        RenderRequestVO,
        SystemPipelineResultVO,
    )
    from modules.system.src.capabilities_system_configuration import (
        CapabilitiesSystemConfiguration,
    )
    from modules.system.src.capabilities_system_progress import (
        CapabilitiesSystemProgress,
    )

    # Build a real orchestrator with a pipeline that raises an EGLError-like
    # exception (not OSError/RuntimeError/TypeError/ValueError/KeyError).
    class _EGLErrorLike(Exception):
        pass

    class _GpuCrashPipeline(ISystemPipelineProtocol):
        @property
        def active(self) -> bool:
            return False

        def render(
            self,
            run_id: Uuid,
            request: RenderRequestVO,
            progress_callback: Callable[[PipelineProgress], None],
        ) -> SystemPipelineResultVO:
            raise _EGLErrorLike("EGL_BAD_ACCESS on worker thread")

        def cancel(self) -> ToggleVO:
            return ToggleVO(value=True)

    controller = SystemOrchestrator(
        configuration=CapabilitiesSystemConfiguration(),
        workspace=MagicMock(
            validate_input=MagicMock(return_value=MagicMock(value=True)),
            prepare=MagicMock(
                return_value=MagicMock(
                    output_path=FilePath(value="/tmp/out.mp4"),
                    workspace_path=FilePath(value="/tmp/ws"),
                    log_path=FilePath(value="/tmp/log.jsonl"),
                )
            ),
        ),
        progress=CapabilitiesSystemProgress(),
        evidence=MagicMock(
            initialize=MagicMock(return_value=MagicMock(value=True)),
            record_progress=MagicMock(return_value=MagicMock(value=True)),
            record_error=MagicMock(return_value=MagicMock(value=True)),
        ),
        pipeline=_GpuCrashPipeline(),
    )

    handle = controller.start_render(
        RenderRequestVO(
            input_path=PsdFilePathVO(value="fixture.psd"),
            output_path=FilePath(value="/tmp/out.mp4"),
        )
    )
    from modules.shared.src.common.taxonomy_common_vo import Duration

    result = controller.wait_for_completion(handle.run_id, timeout=Duration(seconds=30))
    assert result.state is PipelineStage.FAILED, (
        f"EGLError-like exception must produce a FAILED record, got {result.state}"
    )
    assert result.error is not None
    assert "EGL_BAD_ACCESS" in str(result.error.message.value)


# ─── Regression: headless surfaceless EGL platform selection (BUG 1/2) ──


def test_probe_backend_resolves_gpu_on_headless_surfaceless() -> None:
    """On a headless box without DISPLAY/Wayland, the surfaceless EGL platform
    must be selected so ``eglGetDisplay(EGL_DEFAULT_DISPLAY)`` initialises and
    PyOpenGL's contextdata resolves the EGL context. Regression for
    t_4b3807da: without EGL_PLATFORM=surfaceless + PYOPENGL_PLATFORM=egl the
    probe degraded to CPU and GL calls raised "Attempt to retrieve context
    when no valid context".
    """
    assert os.environ.get("EGL_PLATFORM") in (None, "surfaceless"), (
        "EGL_PLATFORM must be surfaceless (or unset) for the headless path"
    )
    assert os.environ.get("PYOPENGL_PLATFORM") in (None, "egl"), (
        "PYOPENGL_PLATFORM must be egl (or unset) for the headless path"
    )
    release()
    backend = CapabilitiesRenderContext().probe_backend()
    assert backend is RenderBackendKind.GPU, (
        f"headless surfaceless probe must resolve to GPU, got {backend}"
    )


def test_init_pipeline_compiles_quad_buffers_on_surfaceless() -> None:
    """``init_pipeline`` must compile the shader + quad VAO/VBO/EBO (the
    glVertexAttribPointer path that previously raised on missing PyOpenGL
    context tracking). Locked down by t_4b3807da.
    """
    release()
    assert init_pipeline(320, 240)
    assert _PIPELINE.program is not None
    assert _PIPELINE.vao is not None
    assert _PIPELINE.vbo is not None
