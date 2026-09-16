from __future__ import annotations

from pathlib import Path
from threading import Event, Thread
from unittest.mock import MagicMock

import pytest

from modules.compositor.src.agent_compositor_orchestrator import (
    CompositorDependencies,
    CompositorOrchestrator,
)
from modules.shared.src.common.taxonomy_pipeline_state_error import (
    PipelineCancelledError,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage
from modules.shared.src.compositor.contract_compositor_aggregate import (
    CompositorAggregate,
)
from modules.shared.src.compositor.taxonomy_compositor_error import (
    RunReservationError,
)


def _orchestrator() -> CompositorOrchestrator:
    """Build an agent with protocol-shaped test doubles."""
    return CompositorOrchestrator(
        CompositorDependencies(
            scripting=MagicMock(),
            animator=MagicMock(),
            canvas_mapping=MagicMock(),
            interaction_ui=MagicMock(),
            photoshop_ui=MagicMock(),
            design_mockup=MagicMock(),
            camera_projection=MagicMock(),
        )
    )


def test_orchestrator_implements_compositor_aggregate() -> None:
    orchestrator = _orchestrator()

    assert isinstance(orchestrator, CompositorAggregate)
    assert orchestrator.active is False
    assert orchestrator.stage.value == "idle"


def test_prepare_scene_reserves_and_releases_single_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    orchestrator = _orchestrator()
    expected = object()

    def execute(_psd_path: Path, _work_dir: Path) -> object:
        assert orchestrator.active is True
        return expected

    monkeypatch.setattr(orchestrator, "_execute_preparation", execute)

    result = orchestrator.prepare_scene(
        tmp_path / "input.psd",
        tmp_path / "work",
    )

    assert result is expected
    assert orchestrator.active is False


def test_orchestrator_rejects_second_video_while_first_is_active(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    orchestrator = _orchestrator()
    started = Event()
    release = Event()
    worker_error: list[BaseException] = []

    def blocking_execute(
        _psd_path: Path, _work_dir: Path
    ) -> object:
        started.set()
        release.wait(timeout=5.0)
        return object()

    monkeypatch.setattr(orchestrator, "_execute_preparation", blocking_execute)

    def run_first() -> None:
        try:
            orchestrator.prepare_scene(
                tmp_path / "first.psd",
                tmp_path / "first-work",
            )
        except RuntimeError as error:
            worker_error.append(error)

    conflict: list[BaseException] = []

    thread = Thread(target=run_first)
    thread.start()
    assert started.wait(timeout=5.0)
    with pytest.raises(RunReservationError, match="already processes one video") as caught:
        orchestrator.prepare_scene(
            tmp_path / "second.psd",
            tmp_path / "second-work",
        )
    conflict.append(caught.value)
    release.set()
    thread.join(timeout=5.0)

    assert not worker_error
    assert orchestrator.active is False
    assert isinstance(conflict[0], RunReservationError)


def test_iter_frames_holds_the_reservation_for_the_whole_stream(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A second video must not start while the first is still streaming (E3).

    Releasing after ``prepare_scene`` would have let two videos overlap for the
    whole encode, because the frames are what the renderer pulls.
    """
    orchestrator = _orchestrator()
    scene = MagicMock(total_frames=3)
    monkeypatch.setattr(
        orchestrator, "_build_scene_frame", lambda _scene, index: index
    )

    stream = orchestrator.iter_frames(scene)
    assert next(stream) == 0
    assert orchestrator.active is True
    with pytest.raises(RunReservationError, match="already processes one video"):
        orchestrator.prepare_scene(tmp_path / "second.psd", tmp_path / "second-work")

    assert list(stream) == [1, 2]
    assert orchestrator.active is False


def test_abandoned_frame_stream_releases_the_reservation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Closing the generator mid-run must free the agent, not wedge it."""
    orchestrator = _orchestrator()
    scene = MagicMock(total_frames=5)
    monkeypatch.setattr(
        orchestrator, "_build_scene_frame", lambda _scene, index: index
    )
    stream = orchestrator.iter_frames(scene)
    next(stream)
    stream.close()
    assert orchestrator.active is False
    expected = object()
    monkeypatch.setattr(orchestrator, "_execute_preparation", lambda *_a: expected)
    assert (
        orchestrator.prepare_scene(tmp_path / "next.psd", tmp_path / "next-work")
        is expected
    )


def test_completed_video_leaves_no_stage_to_reject_the_next_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Two videos must prepare on one orchestrator instance, back to back.

    ``_execute_preparation`` refuses to plan while a stage is active, so a stage
    that survived the first run's release rejected every later video on the same
    instance. A long-lived ``psd-api`` process holds one orchestrator, which made
    its second render fail with ``Pipeline already running`` forever.

    The stubs keep the real method's order — guard first, then report progress —
    because the guard runs inside ``_execute_preparation``, not in the wrapper.
    """
    orchestrator = _orchestrator()
    results = [object(), object()]
    prepared = iter(results)

    def prepare(_psd_path: Path, _work_dir: Path) -> object:
        orchestrator._guard_idle_stage()
        orchestrator._emit_progress(PipelineStage.PLANNING, message="Planning layers")
        return next(prepared)

    monkeypatch.setattr(orchestrator, "_execute_preparation", prepare)

    first = orchestrator.prepare_scene(tmp_path / "first.psd", tmp_path / "first-work")
    assert orchestrator.stage is PipelineStage.IDLE

    second = orchestrator.prepare_scene(
        tmp_path / "second.psd", tmp_path / "second-work"
    )

    assert first is results[0]
    assert second is results[1]


def test_failed_video_leaves_no_stage_to_reject_the_next_one(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A run that dies mid-stage must not wedge the instance either."""
    orchestrator = _orchestrator()

    def fail_halfway(_psd_path: Path, _work_dir: Path) -> object:
        orchestrator._guard_idle_stage()
        orchestrator._emit_progress(PipelineStage.ANIMATING, message="Animating")
        raise PipelineCancelledError("mocked mid-run failure")

    monkeypatch.setattr(orchestrator, "_execute_preparation", fail_halfway)
    with pytest.raises(PipelineCancelledError):
        orchestrator.prepare_scene(tmp_path / "broken.psd", tmp_path / "broken-work")
    assert orchestrator.stage is PipelineStage.IDLE

    expected = object()

    def prepare(_psd_path: Path, _work_dir: Path) -> object:
        orchestrator._guard_idle_stage()
        return expected

    monkeypatch.setattr(orchestrator, "_execute_preparation", prepare)
    assert (
        orchestrator.prepare_scene(tmp_path / "next.psd", tmp_path / "next-work")
        is expected
    )


def test_guard_still_refuses_reentrant_preparation_during_a_run() -> None:
    """Retiring the stage on release must not disarm the re-entrancy guard."""
    orchestrator = _orchestrator()
    orchestrator._acquire_run()
    orchestrator._emit_progress(PipelineStage.COMPOSITING, message="Compositing")

    with pytest.raises(RuntimeError, match="already running"):
        orchestrator._guard_idle_stage()

    orchestrator._release_run()
    orchestrator._guard_idle_stage()
