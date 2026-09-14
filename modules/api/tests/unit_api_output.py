"""FR-006 coverage for output metadata and MP4 download on the API surface.

The System aggregate is stubbed so each run state can be pinned exactly: the
surface must stream a real file only for completed runs whose artifact exists,
and answer every other case with the structured error envelope.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock
from uuid import UUID

from fastapi.testclient import TestClient

from modules.api.src.surface_api_controller import ApiController
from modules.shared.src.common.taxonomy_common_vo import FilePath, FrameCount, Uuid
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)
from modules.shared.src.system.contract_system_aggregate import SystemAggregate
from modules.shared.src.system.taxonomy_system_vo import RunResultVO

RUN_ID = "6f1f2b34-9c1a-4f2e-8a71-0d3b6a2f5c11"
MP4_BYTES = b"\x00\x00\x00\x18ftypmp42\x00\x00\x00\x00mp42isom" + bytes(range(64))


def _envelope(payload: object) -> dict[str, object]:
    """Assert the dashboard error contract and return its inner fields."""
    assert isinstance(payload, dict), payload
    assert set(payload) == {"error"}, payload
    error = payload["error"]
    assert isinstance(error, dict), error
    assert set(error) == {"code", "message", "stage"}, error
    assert isinstance(error["code"], str) and error["code"], error
    assert isinstance(error["message"], str) and error["message"], error
    assert error["stage"] is None or isinstance(error["stage"], str), error
    return dict(error)


def _result(
    state: PipelineStage, video: Path | None = None
) -> RunResultVO:
    """Build terminal run evidence for one controller state."""
    return RunResultVO(
        run_id=Uuid(value=UUID(RUN_ID)),
        state=state,
        input_path=PsdFilePathVO(value="fixtures/sycan-pants.psd"),
        video_path=None if video is None else FilePath(value=str(video)),
        total_frames=FrameCount(value=120),
    )


def _client(result: RunResultVO | None) -> tuple[TestClient, Mock]:
    """Wire the surface onto a stubbed System aggregate."""
    orchestrator = Mock(spec=SystemAggregate)
    orchestrator.get_run_result.return_value = result
    controller = ApiController(
        orchestrator=orchestrator, scripting=Mock(spec=ScriptingAggregate)
    )
    return TestClient(controller.app), orchestrator


def _artifact(tmp_path: Path) -> Path:
    video = tmp_path / "sycan-pants.mp4"
    video.write_bytes(MP4_BYTES)
    return video


def test_output_meta_before_completion_reports_unavailable() -> None:
    client, _ = _client(_result(PipelineStage.ENCODING))
    response = client.get(f"/api/renders/{RUN_ID}/output/meta")
    assert response.status_code == 200, response.text
    assert response.json() == {
        "available": False,
        "video_path": None,
        "size_bytes": None,
        "state": PipelineStage.ENCODING.value,
    }


def test_output_meta_for_completed_run_reports_size(tmp_path: Path) -> None:
    video = _artifact(tmp_path)
    client, _ = _client(_result(PipelineStage.COMPLETED, video))
    body = client.get(f"/api/renders/{RUN_ID}/output/meta").json()
    assert body["available"] is True
    assert body["state"] == PipelineStage.COMPLETED.value
    assert body["video_path"] == str(video)
    assert body["size_bytes"] == len(MP4_BYTES)


def test_output_meta_declares_missing_file_as_unavailable(tmp_path: Path) -> None:
    gone = tmp_path / "deleted.mp4"
    client, _ = _client(_result(PipelineStage.COMPLETED, gone))
    body = client.get(f"/api/renders/{RUN_ID}/output/meta").json()
    assert body["available"] is False
    assert body["size_bytes"] is None
    assert body["video_path"] == str(gone)


def test_output_download_completed_run_streams_mp4(tmp_path: Path) -> None:
    video = _artifact(tmp_path)
    client, _ = _client(_result(PipelineStage.COMPLETED, video))
    response = client.get(f"/api/renders/{RUN_ID}/output")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("video/mp4")
    assert response.headers["content-length"] == str(len(MP4_BYTES))
    assert "sycan-pants.mp4" in response.headers["content-disposition"]
    assert response.content == MP4_BYTES


def test_output_download_before_completion_returns_structured_error(
    tmp_path: Path
) -> None:
    video = _artifact(tmp_path)
    client, _ = _client(_result(PipelineStage.COMPOSITING, video))
    response = client.get(f"/api/renders/{RUN_ID}/output")
    assert response.status_code == 409
    error = _envelope(response.json())
    assert error["code"] == "OUTPUT_UNAVAILABLE"
    assert error["stage"] == PipelineStage.COMPOSITING.value
    assert response.headers["content-type"].startswith("application/json")


def test_output_download_for_failed_run_returns_structured_error(
    tmp_path: Path
) -> None:
    video = _artifact(tmp_path)
    client, _ = _client(_result(PipelineStage.FAILED, video))
    response = client.get(f"/api/renders/{RUN_ID}/output")
    assert response.status_code == 409
    assert _envelope(response.json())["code"] == "OUTPUT_UNAVAILABLE"
    assert response.content != video.read_bytes()


def test_output_download_for_cancelled_run_reports_cancelled_state() -> None:
    client, _ = _client(_result(PipelineStage.CANCELLED))
    response = client.get(f"/api/renders/{RUN_ID}/output")
    assert response.status_code == 409
    error = _envelope(response.json())
    assert error["stage"] == PipelineStage.CANCELLED.value
    assert PipelineStage.CANCELLED.value in error["message"]


def test_output_download_completed_with_missing_file_returns_404(
    tmp_path: Path
) -> None:
    gone = tmp_path / "swept-away.mp4"
    client, _ = _client(_result(PipelineStage.COMPLETED, gone))
    response = client.get(f"/api/renders/{RUN_ID}/output")
    assert response.status_code == 404
    error = _envelope(response.json())
    assert error["code"] == "OUTPUT_UNAVAILABLE"
    assert error["stage"] == PipelineStage.COMPLETED.value


def test_output_error_body_never_leaks_a_download_link(tmp_path: Path) -> None:
    video = _artifact(tmp_path)
    client, _ = _client(_result(PipelineStage.ENCODING, video))
    response = client.get(f"/api/renders/{RUN_ID}/output")
    assert response.status_code == 409
    assert "video_path" not in response.text
    assert str(video) not in response.text


def test_output_download_unknown_run_returns_not_found_envelope() -> None:
    client, _ = _client(None)
    response = client.get(f"/api/renders/{RUN_ID}/output")
    assert response.status_code == 404
    assert _envelope(response.json())["code"] == "RUN_NOT_FOUND"


def test_output_meta_unknown_run_returns_not_found_envelope() -> None:
    client, _ = _client(None)
    response = client.get(f"/api/renders/{RUN_ID}/output/meta")
    assert response.status_code == 404
    assert _envelope(response.json())["code"] == "RUN_NOT_FOUND"


def test_output_routes_ask_the_controller_for_the_requested_run() -> None:
    client, orchestrator = _client(None)
    client.get(f"/api/renders/{RUN_ID}/output")
    called = orchestrator.get_run_result.call_args.args[0]
    assert isinstance(called, Uuid)
    assert str(called.value) == RUN_ID
