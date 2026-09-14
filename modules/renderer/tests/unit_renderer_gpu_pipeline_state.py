"""Unit tests for the typed, locked EGL pipeline state container.

``_PIPELINE`` used to be a stringly-typed dict mutated without any
synchronization: the bound-thread check in ``_bind_pipeline_current`` and the
``eglMakeCurrent`` that followed could interleave between two threads
(TOCTOU), and the initialization guard in ``init_pipeline`` could be read while
another thread was mid-transition. The state is now a fixed-schema dataclass
whose transitions are guarded by ``_PIPELINE_LOCK``.

These tests pin the replacement contract without needing real EGL: the legacy
dict keys still exist as typed attributes, ``bound_pid`` is stamped at init
completion (fork detection), and make-current invocations never overlap.
"""

import os
import threading
import time
from dataclasses import MISSING, fields
from unittest.mock import MagicMock

import pytest

from modules.renderer.src import utility_gpu_rasterizer
from modules.renderer.src.utility_gpu_rasterizer import (
    _PIPELINE,
    _bind_pipeline_current,
    init_pipeline,
)
from modules.shared.src.renderer.taxonomy_renderer_vo import EglPipelineState

# The keys the stringly-typed dict used to expose. Each must survive as a
# typed attribute on the replacement container.
_LEGACY_KEYS = (
    "display",
    "context",
    "surface",
    "program",
    "vao",
    "vbo",
    "ebo",
    "size",
    "initialized",
    "bound_thread_id",
)

def _reset_pipeline_state() -> None:
    """Restore every ``_PIPELINE`` attribute to its declared default."""
    for state_field in fields(EglPipelineState):
        if state_field.default is not MISSING:
            setattr(_PIPELINE, state_field.name, state_field.default)
        elif state_field.default_factory is not MISSING:
            factory = state_field.default_factory
            setattr(_PIPELINE, state_field.name, factory())

@pytest.fixture(autouse=True)
def _isolate_pipeline_state() -> object:
    """The pipeline object is process-global; keep tests from leaking state."""
    _reset_pipeline_state()
    yield
    _reset_pipeline_state()

def test_pipeline_state_is_typed_container_with_legacy_schema() -> None:
    """``_PIPELINE`` is a dataclass exposing every former dict key."""
    assert isinstance(_PIPELINE, EglPipelineState)
    attribute_names = {state_field.name for state_field in fields(EglPipelineState)}
    assert set(_LEGACY_KEYS) <= attribute_names
    assert _PIPELINE.size == (0, 0)
    assert _PIPELINE.initialized is False
    assert _PIPELINE.bound_thread_id is None
    assert _PIPELINE.bound_pid == os.getpid()

def test_init_pipeline_stamps_typed_state_and_pid(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """After init, the attributes hold what the old dict keys held."""
    display, context, surface = MagicMock(), MagicMock(), MagicMock()
    program, vao, vbo, ebo = (MagicMock(), MagicMock(), MagicMock(), MagicMock())

    def _fake_setup(width: int, height: int) -> bool:
        _PIPELINE.display = display
        _PIPELINE.context = context
        _PIPELINE.surface = surface
        return True

    def _fake_compile() -> None:
        _PIPELINE.program = program
        _PIPELINE.vao = vao
        _PIPELINE.vbo = vbo
        _PIPELINE.ebo = ebo

    monkeypatch.setattr(
        utility_gpu_rasterizer, "_setup_egl_context", _fake_setup
    )
    monkeypatch.setattr(
        utility_gpu_rasterizer, "_compile_gl_pipeline", _fake_compile
    )
    monkeypatch.setattr(
        utility_gpu_rasterizer,
        "_release_current_thread_binding",
        lambda: None,
    )

    assert init_pipeline(80, 60) is True
    assert _PIPELINE.display is display
    assert _PIPELINE.context is context
    assert _PIPELINE.surface is surface
    assert _PIPELINE.program is program
    assert _PIPELINE.vao is vao
    assert _PIPELINE.vbo is vbo
    assert _PIPELINE.ebo is ebo
    assert _PIPELINE.size == (80, 60)
    assert _PIPELINE.initialized is True
    assert _PIPELINE.bound_pid == os.getpid(), (
        "init must stamp the owning pid so fork-inherited stale EGL handles "
        "are detectable"
    )

def test_concurrent_bind_never_overlaps_make_current(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Two threads binding at once must serialize inside the pipeline lock.

    ``_egl_make_current`` is faked with a concurrency probe: it counts how many
    invocations are in flight at once. With the check-and-set sequence locked,
    the peak can only be one.
    """
    probe_lock = threading.Lock()
    in_flight = 0
    peak = 0

    def _fake_make_current(display: object, surface: object, ctx: object) -> bool:
        nonlocal in_flight, peak
        with probe_lock:
            in_flight += 1
            peak = max(peak, in_flight)
        time.sleep(0.05)
        with probe_lock:
            in_flight -= 1
        return True

    _PIPELINE.display = MagicMock()
    _PIPELINE.surface = MagicMock()
    _PIPELINE.context = MagicMock()
    _PIPELINE.bound_thread_id = None
    monkeypatch.setattr(
        utility_gpu_rasterizer, "_egl_make_current", _fake_make_current
    )

    barrier = threading.Barrier(2)
    results: dict[int, bool] = {}
    results_lock = threading.Lock()

    def _bind() -> None:
        barrier.wait(timeout=10)
        bound = _bind_pipeline_current()
        with results_lock:
            results[threading.get_ident()] = bound

    threads = [
        threading.Thread(target=_bind, name=f"bind-{index}", daemon=True)
        for index in range(2)
    ]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=30)

    assert all(thread.is_alive() is False for thread in threads), (
        "binding threads must not deadlock"
    )
    assert peak == 1, (
        f"eglMakeCurrent invocations overlapped (peak concurrency {peak})"
    )
    assert len(results) == 2 and all(results.values())
    assert _PIPELINE.bound_thread_id in results, (
        "bound_thread_id must record one of the threads that bound"
    )

def test_bind_reports_not_bound_when_pipeline_handles_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An uninitialized pipeline must refuse the bind, not call EGL."""
    calls: list[object] = []
    monkeypatch.setattr(
        utility_gpu_rasterizer,
        "_egl_make_current",
        lambda *_a: calls.append(_a) or True,
    )

    assert _bind_pipeline_current() is False
    assert calls == []
    assert _PIPELINE.bound_thread_id is None
