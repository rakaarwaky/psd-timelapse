"""WP-04 4.2: the run-events SSE stream carries state, progress, terminal."""

from __future__ import annotations

from unittest.mock import MagicMock
from uuid import UUID

from fastapi.testclient import TestClient

from modules.api.src.surface_api_controller import ApiController
from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.system.taxonomy_system_vo import (
    MessageVO,
    ProgressSnapshotVO,
    RunResultVO,
)

RUN_ID = "6f1c9a2e-0000-4000-8000-00000000000e"


class _FakeOrchestrator:
    """Duck-typed System aggregate exposing only what the events stream reads."""

    def __init__(self) -> None:
        self._run_id = Uuid(value=UUID(RUN_ID))
        self._result_reads = 0

    def get_progress(self, run_id: Uuid | None = None) -> ProgressSnapshotVO:
        if run_id != self._run_id:
            raise KeyError(run_id)
        return ProgressSnapshotVO(
            run_id=self._run_id,
            progress=PipelineProgress(
                stage=PipelineStage.COMPOSITING, current=40, total=100
            ),
            message=MessageVO(value="compositing"),
            overall_percent=40.0,
        )

    def get_run_result(self, run_id: Uuid | None = None) -> RunResultVO | None:
        if run_id != self._run_id:
            return None
        self._result_reads += 1
        # 404-guard reads, then at least one non-terminal poll, then terminal.
        if self._result_reads <= 2:
            return None
        return RunResultVO(
            run_id=self._run_id,
            state=PipelineStage.COMPLETED,
            input_path=PsdFilePathVO(value="fixtures/sycan-pants.psd"),
        )


def _client() -> TestClient:
    controller = ApiController(_FakeOrchestrator(), MagicMock())
    return TestClient(controller.app)


def test_events_stream_emits_progress_then_terminal() -> None:
    body = _client().get(f"/api/renders/{RUN_ID}/events").text
    assert "event: progress" in body
    assert "event: terminal" in body
    assert "text/event-stream" in body or "data:" in body
    # The stream closes at the terminal event; no trailing duplicate.
    assert body.count("event: terminal") == 1


def test_events_stream_404s_for_unknown_run() -> None:
    other = "00000000-0000-4000-8000-000000000000"
    response = _client().get(f"/api/renders/{other}/events")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RUN_NOT_FOUND"


def test_events_stream_400s_for_malformed_run_id() -> None:
    response = _client().get("/api/renders/not-a-uuid/events")
    assert response.status_code == 400
