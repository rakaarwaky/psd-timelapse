from __future__ import annotations

from pathlib import Path
from threading import Event, Thread
from unittest.mock import MagicMock

import pytest

from modules.compositor.src.agent_compositor_orchestrator import CompositorOrchestrator
from modules.shared.src.compositor.contract_compositor_aggregate import (
    CompositorAggregate,
    CompositorDependencies,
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
            technical_rendering=MagicMock(),
        )
    )


def test_orchestrator_implements_render_aggregate() -> None:
    orchestrator = _orchestrator()

    assert isinstance(orchestrator, CompositorAggregate)
    assert orchestrator.active is False
    assert orchestrator.stage.value == "idle"


def test_render_reserves_and_releases_single_run(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    orchestrator = _orchestrator()
    expected = object()

    def execute(_psd_path: Path, _output_path: Path, _work_dir: Path) -> object:
        assert orchestrator.active is True
        return expected

    monkeypatch.setattr(orchestrator, "_execute_render", execute)

    result = orchestrator.render(
        tmp_path / "input.psd",
        tmp_path / "output.mp4",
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
        _psd_path: Path, _output_path: Path, _work_dir: Path
    ) -> object:
        started.set()
        release.wait(timeout=5.0)
        return object()

    monkeypatch.setattr(orchestrator, "_execute_render", blocking_execute)

    def run_first() -> None:
        try:
            orchestrator.render(
                tmp_path / "first.psd",
                tmp_path / "first.mp4",
                tmp_path / "first-work",
            )
        except RuntimeError as error:
            worker_error.append(error)

    thread = Thread(target=run_first)
    thread.start()
    assert started.wait(timeout=5.0)
    with pytest.raises(RuntimeError, match="already processes one video"):
        orchestrator.render(
            tmp_path / "second.psd",
            tmp_path / "second.mp4",
            tmp_path / "second-work",
        )
    release.set()
    thread.join(timeout=5.0)

    assert not worker_error
    assert orchestrator.active is False
