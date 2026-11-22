"""WP-04 4.2: the run-events SSE stream carries state, progress, terminal."""

from __future__ import annotations

import json
from unittest.mock import MagicMock
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from modules.api.src.surface_api_controller import ApiController
from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.system.taxonomy_system_error import SystemErrorCode
from modules.shared.src.system.taxonomy_system_vo import (
    MessageVO,
    ProgressSnapshotVO,
    RunErrorVO,
    RunResultVO,
    SystemOperationVO,
    SystemRequestVO,
    SystemResponseVO,
)

RUN_ID = "6f1c9a2e-0000-4000-8000-00000000000e"


class _FakeOrchestrator:
    """Duck-typed System aggregate exposing only what the events stream reads."""

    def __init__(
        self,
        terminal_result: RunResultVO | None = None,
        *,
        guard_reads: int = 3,
    ) -> None:
        self._run_id = Uuid(value=UUID(RUN_ID))
        self._result_reads = 0
        self._terminal_result = terminal_result or RunResultVO(
            run_id=self._run_id,
            state=PipelineStage.COMPLETED,
            input_path=PsdFilePathVO(value="fixtures/sycan-pants.psd"),
        )
        # How many get_run_result reads still answer None: the 404 guard, the
        # stream-opening state read, and the polls before the terminal frame.
        self._guard_reads = guard_reads

    def execute(self, request: SystemRequestVO) -> SystemResponseVO:
        if request.operation == SystemOperationVO.GET_PROGRESS:
            if request.run_id != self._run_id:
                raise KeyError(request.run_id)
            return SystemResponseVO(
                operation=request.operation,
                progress=ProgressSnapshotVO(
                    run_id=self._run_id,
                    progress=PipelineProgress(
                        stage=PipelineStage.COMPOSITING, current=40, total=100
                    ),
                    message=MessageVO(value="compositing"),
                    overall_percent=40.0,
                ),
            )
        if request.operation == SystemOperationVO.GET_RUN_RESULT:
            if request.run_id != self._run_id:
                return SystemResponseVO(operation=request.operation, result=None)
            self._result_reads += 1
            if self._result_reads <= self._guard_reads:
                return SystemResponseVO(operation=request.operation, result=None)
            return SystemResponseVO(
                operation=request.operation, result=self._terminal_result
            )
        return SystemResponseVO(operation=request.operation)


def _client(fake: _FakeOrchestrator | None = None) -> TestClient:
    controller = ApiController(fake or _FakeOrchestrator(), MagicMock())
    return TestClient(controller.app)


def _events(body: str) -> list[str]:
    """Return the stream's event names in the order they appear."""
    return [
        line.split(": ", 1)[1]
        for line in body.splitlines()
        if line.startswith("event: ")
    ]


def _data_after(body: str, name: str) -> dict[str, object]:
    """Return the JSON payload of the first frame carrying event ``name``."""
    lines = body.splitlines()
    return json.loads(lines[lines.index(f"event: {name}") + 1].removeprefix("data: "))


def _failed_result(state: PipelineStage, code: SystemErrorCode) -> RunResultVO:
    return RunResultVO(
        run_id=Uuid(value=UUID(RUN_ID)),
        state=state,
        input_path=PsdFilePathVO(value="fixtures/sycan-pants.psd"),
        error=RunErrorVO(
            code=code,
            message=MessageVO(value="stage exploded"),
            stage=PipelineStage.COMPOSITING,
        ),
    )


def test_events_stream_orders_state_then_progress_then_terminal() -> None:
    """FRD § 3.1: the stream opens with the run's state and closes with terminal."""
    body = _client().get(f"/api/renders/{RUN_ID}/events").text
    assert _events(body) == ["state", "progress", "terminal"]
    state = _data_after(body, "state")
    assert state["run_id"] == RUN_ID
    assert state["state"] == "compositing"
    assert state["stage"] == "compositing"
    # The stream closes at the terminal event; no trailing duplicate.
    assert body.count("event: terminal") == 1


def test_event_ids_increase_monotonically_across_the_stream() -> None:
    """FRD § 3.1: each frame's id is the stream sequence number, never reused."""
    body = _client().get(f"/api/renders/{RUN_ID}/events").text
    ids = [
        int(line.split(": ", 1)[1])
        for line in body.splitlines()
        if line.startswith("id: ")
    ]
    assert ids == sorted(ids)
    assert len(ids) == len(set(ids))
    assert len(ids) == len(_events(body))


def test_reconnect_re_emits_state_without_replaying_progress() -> None:
    """A reconnect is a fresh GET: state first, then live events, never replay."""
    fake = _FakeOrchestrator()
    client = _client(fake)
    first = client.get(f"/api/renders/{RUN_ID}/events").text
    assert _events(first) == ["state", "progress", "terminal"]
    # The run is terminal by now: the second stream still opens with state —
    # carrying the terminal state with no active stage — and does not replay.
    second = client.get(f"/api/renders/{RUN_ID}/events").text
    names = _events(second)
    assert names[0] == "state"
    assert "progress" not in names
    state = _data_after(second, "state")
    assert state["state"] == "completed"
    assert state["stage"] is None


@pytest.mark.parametrize(
    ("terminal_state", "code"),
    [
        (PipelineStage.FAILED, SystemErrorCode.COMPOSITING_FAILED),
        (PipelineStage.CANCELLED, SystemErrorCode.CANCELED_BY_CALLER),
    ],
)
def test_terminal_failed_and_cancelled_arrive_verbatim(
    terminal_state: PipelineStage, code: SystemErrorCode
) -> None:
    """FRD § 3.1: non-success terminal states never masquerade as success."""
    fake = _FakeOrchestrator(_failed_result(terminal_state, code), guard_reads=0)
    body = _client(fake).get(f"/api/renders/{RUN_ID}/events").text
    names = _events(body)
    assert names[0] == "state"
    assert names[-1] == "terminal"
    assert "progress" not in names
    opening = _data_after(body, "state")
    assert opening["state"] == terminal_state.value
    assert opening["stage"] is None
    terminal = _data_after(body, "terminal")
    assert terminal["state"] == terminal_state.value
    error = terminal["error"]
    assert isinstance(error, dict)
    assert error["code"] == code.value


def test_events_stream_404s_for_unknown_run() -> None:
    other = "00000000-0000-4000-8000-000000000000"
    response = _client().get(f"/api/renders/{other}/events")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RUN_NOT_FOUND"


def test_events_stream_400s_for_malformed_run_id() -> None:
    response = _client().get("/api/renders/not-a-uuid/events")
    assert response.status_code == 400
