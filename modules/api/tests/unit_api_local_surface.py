"""Local-profile transport guarantees for the API surface.

Covers the confinement rules that keep an unauthenticated loopback server from
becoming a remote file writer or a cross-origin target (WP-01): the CORS origin
set, the accepted ``output_path`` values, the correlation identifier stamped on
every call, the single polled run view, and the shape of the published OpenAPI
document.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from modules.api.src.surface_api_controller import ApiController
from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    FrameCount,
    Uuid,
)
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.common.utility_common_output_policy import (
    resolve_for_write,
)
from modules.shared.src.common.utility_common_request_context import (
    REQUEST_ID_HEADER,
    current_request_id,
)
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)
from modules.shared.src.system.contract_system_aggregate import (
    ISystemAggregate,
)
from modules.shared.src.system.taxonomy_system_error import (
    SystemControllerError,
    SystemErrorCode,
)
from modules.shared.src.system.taxonomy_system_utility_vo import (
    API_CORS_ORIGINS_ENV_VAR,
    HOSTED_PROFILE_ENV_VAR,
    LOOPBACK_ORIGIN_REGEX,
)
from modules.shared.src.system.taxonomy_system_vo import (
    MessageVO,
    ProgressSnapshotVO,
    RenderRequestVO,
    RunErrorVO,
    RunHandleVO,
    RunResultVO,
    SystemConfigVO,
    SystemOperationVO,
    SystemRequestVO,
    SystemResponseVO,
)

RUN_ID = "6f1f2b34-9c1a-4f2e-8a71-0d3b6a2f5c11"
ALLOW_ANY_OUTPUT_ENV_VAR = "PSD_TL_ALLOW_ANY_OUTPUT"

DOCUMENTED_ROUTES = {
    ("/api/auth/login", "post"),
    ("/api/health", "get"),
    ("/api/config", "get"),
    ("/api/inspect", "post"),
    ("/api/upload", "post"),
    ("/api/renders", "get"),
    ("/api/renders", "post"),
    ("/api/renders/{run_id}", "get"),
    ("/api/renders/{run_id}/cancel", "post"),
    ("/api/renders/{run_id}/events", "get"),
    ("/api/renders/{run_id}/output", "get"),
    ("/api/renders/{run_id}/output/meta", "get"),
    ("/api/renders/{run_id}/progress", "get"),
    ("/api/renders/{run_id}/retry", "post"),
    ("/api/renders/{run_id}/view", "get"),
}


def _config(tmp_path: Path) -> SystemConfigVO:
    """Return a configuration whose managed dirs are ``tmp_path``."""
    managed = FilePath(value=str(tmp_path))
    return SystemConfigVO(output_dir=managed, workspace_dir=managed)


def _client(
    tmp_path: Path | None = None, result: RunResultVO | None = None
) -> tuple[TestClient, Mock]:
    """Wire the surface onto a stubbed System aggregate."""
    orchestrator = Mock(spec=ISystemAggregate)
    # For tests that need get_state / get_run_result on the same mock,
    # _set_execute_result helpers below set the return per operation.
    orchestrator.execute.side_effect = _make_execute_side_effect(
        config=_config(tmp_path if tmp_path is not None else Path("/non-managed-dir")),
        result=result,
    )
    controller = ApiController(
        orchestrator=orchestrator, scripting=Mock(spec=ScriptingAggregate)
    )
    return TestClient(controller.app), orchestrator


def _make_execute_side_effect(
    config: object,
    result: RunResultVO | None = None,
    state: PipelineStage = PipelineStage.IDLE,
    progress: ProgressSnapshotVO | None = None,
    handle: object | None = None,
    cancelled: bool = False,
    raise_conflict: bool = False,
    raise_keyerror: bool = False,
):
    """Return a side_effect function that dispatches on request.operation."""

    def _side_effect(request: object) -> object:
        assert isinstance(request, SystemRequestVO)
        if raise_conflict:
            raise SystemControllerError(
                SystemErrorCode.ACTIVE_JOB_CONFLICT,
                MessageVO(value="A render is already active"),
                PipelineStage.COMPOSITING,
            )
        op = request.operation
        if op == SystemOperationVO.LOAD_CONFIG:
            return SystemResponseVO(operation=op, config=config)
        if op == SystemOperationVO.GET_STATE:
            return SystemResponseVO(operation=op, state=state)
        if op == SystemOperationVO.GET_RUN_RESULT:
            return SystemResponseVO(operation=op, result=result)
        if op == SystemOperationVO.GET_PROGRESS:
            if raise_keyerror:
                raise KeyError(request.run_id)
            return SystemResponseVO(operation=op, progress=progress)
        if op == SystemOperationVO.START_RENDER:
            return SystemResponseVO(operation=op, handle=handle)
        if op == SystemOperationVO.RETRY_RENDER:
            return SystemResponseVO(operation=op, handle=handle)
        if op == SystemOperationVO.CANCEL_RENDER:
            return SystemResponseVO(operation=op, cancelled=cancelled)
        return SystemResponseVO(operation=op)

    return _side_effect


def _start_render_args(orchestrator: Mock) -> RenderRequestVO:
    """Return the RenderRequestVO the controller handed to the START_RENDER call."""
    calls = [
        call
        for call in orchestrator.execute.call_args_list
        if call.args and call.args[0].operation == SystemOperationVO.START_RENDER
    ]
    assert calls, "no START_RENDER operation was dispatched"
    return calls[0].args[0].request


def _no_start_render_dispatched(orchestrator: Mock) -> bool:
    """Return True when no START_RENDER operation was ever dispatched."""
    return all(
        call.args and call.args[0].operation != SystemOperationVO.START_RENDER
        for call in orchestrator.execute.call_args_list
    )


def _result(
    state: PipelineStage, video: Path | None = None, error: bool = False
) -> RunResultVO:
    """Build terminal run evidence for one controller state."""
    return RunResultVO(
        run_id=Uuid(value=UUID(RUN_ID)),
        state=state,
        input_path=PsdFilePathVO(value="fixtures/sycan-pants.psd"),
        video_path=None if video is None else FilePath(value=str(video)),
        total_frames=FrameCount(value=120),
        error=(
            None
            if not error
            else RunErrorVO(
                code=SystemErrorCode.COMPOSITING_FAILED,
                message=MessageVO(value="frame failed"),
                stage=PipelineStage.COMPOSITING,
            )
        ),
    )


# ─── CORS (1.1) ───────────────────────────────────────────
@pytest.mark.parametrize(
    "origin",
    [
        "http://localhost:5173",
        "http://127.0.0.1:8000",
        "http://[::1]:3000",
        "https://localhost",
    ],
)
def test_cors_allows_loopback_origins(origin: str) -> None:
    client, _ = _client()
    response = client.get("/api/health", headers={"origin": origin})
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin


@pytest.mark.parametrize(
    "origin",
    ["http://evil.example.com", "http://10.0.0.8:5173", "http://localhost.evil.test"],
)
def test_cors_denies_non_loopback_origins(origin: str) -> None:
    client, _ = _client()
    response = client.get("/api/health", headers={"origin": origin})
    assert "access-control-allow-origin" not in response.headers


def test_cors_never_installs_a_wildcard(monkeypatch) -> None:
    monkeypatch.setenv(API_CORS_ORIGINS_ENV_VAR, "*")
    client, _ = _client()
    response = client.get("/api/health", headers={"origin": "http://anyone.test"})
    assert "access-control-allow-origin" not in response.headers
    assert "*" not in response.headers.values()


def test_cors_extras_are_added_to_the_loopback_set(monkeypatch) -> None:
    monkeypatch.setenv(API_CORS_ORIGINS_ENV_VAR, "http://dash.example:9000, ,*")
    client, _ = _client()
    extra = client.get("/api/health", headers={"origin": "http://dash.example:9000"})
    loopback = client.get("/api/health", headers={"origin": "http://localhost:5173"})
    stranger = client.get("/api/health", headers={"origin": "http://other.test"})
    assert extra.headers.get("access-control-allow-origin") == (
        "http://dash.example:9000"
    )
    assert loopback.headers.get("access-control-allow-origin") == (
        "http://localhost:5173"
    )
    assert "access-control-allow-origin" not in stranger.headers


def test_loopback_origin_regex_covers_localhost_v4_and_v6() -> None:
    import re

    pattern = re.compile(LOOPBACK_ORIGIN_REGEX)
    for origin in ("http://localhost", "http://127.0.0.1:8080", "http://[::1]:9"):
        assert pattern.fullmatch(origin), origin
    for origin in ("http://LOCALHOST.evil.test", "http://127.0.0.1.evil.test"):
        assert not pattern.fullmatch(origin), origin


# ─── output_path confinement (1.2) ────────────────────────
def test_rejects_directory_output_path(tmp_path: Path) -> None:
    client, _ = _client(tmp_path)
    response = client.post(
        "/api/renders",
        json={"input_path": "fixture.psd", "output_path": str(tmp_path)},
    )
    assert response.status_code == 400
    assert "directory" in response.json()["error"]["message"]


def test_rejects_non_mp4_output_path(tmp_path: Path) -> None:
    client, orchestrator = _client(tmp_path)
    response = client.post(
        "/api/renders",
        json={
            "input_path": "fixture.psd",
            "output_path": str(tmp_path / "notes.txt"),
        },
    )
    assert response.status_code == 400
    assert ".mp4" in response.json()["error"]["message"]
    assert _no_start_render_dispatched(orchestrator)


def test_rejects_output_path_outside_the_managed_dirs(tmp_path: Path) -> None:
    outside = tmp_path.parent / "elsewhere.mp4"
    client, orchestrator = _client(tmp_path)
    response = client.post(
        "/api/renders",
        json={"input_path": "fixture.psd", "output_path": str(outside)},
    )
    assert response.status_code == 400
    message = response.json()["error"]["message"]
    assert ALLOW_ANY_OUTPUT_ENV_VAR in message
    assert _no_start_render_dispatched(orchestrator)


def test_rejects_symlink_that_escapes_the_managed_dirs(tmp_path: Path) -> None:
    outside = tmp_path.parent / "outside.mp4"
    outside.write_bytes(b"")
    link = tmp_path / "inside.mp4"
    link.symlink_to(outside)
    client, orchestrator = _client(tmp_path)
    response = client.post(
        "/api/renders",
        json={"input_path": "fixture.psd", "output_path": str(link)},
    )
    assert response.status_code == 400
    assert "resolves outside" in response.json()["error"]["message"]
    assert _no_start_render_dispatched(orchestrator)
    assert outside.read_bytes() == b""


def test_allows_output_path_inside_the_managed_dirs(tmp_path: Path) -> None:
    client, orchestrator = _client(tmp_path)
    orchestrator.execute.side_effect = _make_execute_side_effect(
        config=_config(tmp_path),
        handle=RunHandleVO(
            run_id=Uuid(value=UUID(RUN_ID)),
            state=PipelineStage.VALIDATING,
            input_path=PsdFilePathVO(value="fixture.psd"),
        ),
    )
    inside = tmp_path / "run" / "movie.mp4"
    response = client.post(
        "/api/renders",
        json={"input_path": "fixture.psd", "output_path": str(inside)},
    )
    assert response.status_code == 200, response.text
    accepted = _start_render_args(orchestrator)
    assert accepted.output_path is not None
    assert accepted.output_path.value == str(resolve_for_write(inside))


def test_allow_any_output_env_var_lifts_confinement(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setenv(ALLOW_ANY_OUTPUT_ENV_VAR, "1")
    client, orchestrator = _client(tmp_path)
    orchestrator.execute.side_effect = _make_execute_side_effect(
        config=_config(tmp_path),
        handle=RunHandleVO(
            run_id=Uuid(value=UUID(RUN_ID)),
            state=PipelineStage.VALIDATING,
            input_path=PsdFilePathVO(value="fixture.psd"),
        ),
    )
    response = client.post(
        "/api/renders",
        json={"input_path": "fixture.psd", "output_path": "/elsewhere/movie.mp4"},
    )
    assert response.status_code == 200, response.text


def test_hosted_profile_ignores_the_allow_any_output_override(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """D2: the escape hatch is a local-terminal decision, never a hosted one."""
    monkeypatch.setenv(ALLOW_ANY_OUTPUT_ENV_VAR, "1")
    monkeypatch.setenv(HOSTED_PROFILE_ENV_VAR, "1")
    client, orchestrator = _client(tmp_path)
    response = client.post(
        "/api/renders",
        json={"input_path": "fixture.psd", "output_path": "/elsewhere/movie.mp4"},
    )
    assert response.status_code == 400
    assert "resolves outside" in response.json()["error"]["message"]
    assert _no_start_render_dispatched(orchestrator)


def test_confinement_lift_and_hosted_refusal_write_audit_lines(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Each evaluated override writes exactly one audit log line (both outcomes)."""
    lines: list[str] = []

    class _RecordingLogger:
        def warning(self, message: str, *args: object) -> None:
            lines.append(message % args)

    monkeypatch.setattr(
        "modules.shared.src.common.utility_common_output_policy._LOGGER",
        _RecordingLogger(),
    )
    monkeypatch.setenv(ALLOW_ANY_OUTPUT_ENV_VAR, "1")
    client, orchestrator = _client(tmp_path)
    orchestrator.execute.side_effect = _make_execute_side_effect(
        config=_config(tmp_path),
        handle=RunHandleVO(
            run_id=Uuid(value=UUID(RUN_ID)),
            state=PipelineStage.VALIDATING,
            input_path=PsdFilePathVO(value="fixture.psd"),
        ),
    )
    body = {"input_path": "fixture.psd", "output_path": "/elsewhere/movie.mp4"}
    assert client.post("/api/renders", json=body).status_code == 200
    assert sum("confinement lifted" in line for line in lines) == 1
    lines.clear()
    monkeypatch.setenv(HOSTED_PROFILE_ENV_VAR, "1")
    assert client.post("/api/renders", json=body).status_code == 400
    assert sum("ignored" in line for line in lines) == 1


def test_in_use_output_path_answers_409_not_400(tmp_path: Path) -> None:
    """A legal path claimed by the active run is a conflict, not bad input."""
    client, orchestrator = _client(tmp_path)
    requested = tmp_path / "movie.mp4"

    def _conflict(request: object) -> object:
        del request
        raise SystemControllerError(
            SystemErrorCode.ACTIVE_JOB_CONFLICT,
            MessageVO(value="A render is already active"),
            PipelineStage.COMPOSITING,
        )

    orchestrator.execute.side_effect = _conflict
    response = client.post(
        "/api/renders",
        json={"input_path": "fixture.psd", "output_path": str(requested)},
    )
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ACTIVE_JOB_CONFLICT"


# ─── run view (1.9) ──────────────────────────────────────
def test_run_view_reports_the_five_documented_fields(tmp_path: Path) -> None:
    video = tmp_path / "movie.mp4"
    video.write_bytes(b"x")
    client, orchestrator = _client(tmp_path, _result(PipelineStage.COMPLETED, video))
    snapshot = ProgressSnapshotVO(
        run_id=Uuid(value=UUID(RUN_ID)),
        progress=PipelineProgress(
            stage=PipelineStage.COMPOSITING, current=60, total=120
        ),
        overall_percent=50.0,
    )
    orchestrator.execute.side_effect = _make_execute_side_effect(
        config=_config(tmp_path),
        result=_result(PipelineStage.COMPLETED, video),
        progress=snapshot,
    )
    response = client.get(f"/api/renders/{RUN_ID}/view")
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body) == {
        "run_id",
        "stage",
        "progress",
        "output_path",
        "error",
    }, body
    assert body["run_id"] == RUN_ID
    assert body["progress"] == 50.0
    assert body["output_path"] == str(video)
    assert body["error"] is None


def test_run_view_of_a_running_run_has_no_output_yet(tmp_path: Path) -> None:
    client, orchestrator = _client(tmp_path)
    orchestrator.execute.side_effect = _make_execute_side_effect(
        config=_config(tmp_path),
        progress=ProgressSnapshotVO(
            run_id=Uuid(value=UUID(RUN_ID)),
            progress=PipelineProgress(
                stage=PipelineStage.ANIMATING, current=12, total=120
            ),
            overall_percent=10.0,
        ),
    )
    body = client.get(f"/api/renders/{RUN_ID}/view").json()
    assert body["stage"] == PipelineStage.ANIMATING.value
    assert body["output_path"] is None
    assert body["error"] is None


def test_run_view_of_a_failed_run_names_the_error(tmp_path: Path) -> None:
    client, _ = _client(tmp_path, _result(PipelineStage.FAILED, error=True))
    body = client.get(f"/api/renders/{RUN_ID}/view").json()
    assert body["stage"] == PipelineStage.FAILED.value
    assert body["output_path"] is None
    assert body["error"] is not None
    assert body["error"]["code"] == "COMPOSITING_FAILED"


def test_run_view_unknown_run_returns_404(tmp_path: Path) -> None:
    client, _ = _client(tmp_path)
    response = client.get(f"/api/renders/{RUN_ID}/view")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RUN_NOT_FOUND"


def test_run_view_rejects_a_malformed_run_id() -> None:
    client, _ = _client()
    response = client.get("/api/renders/not-a-uuid/view")
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "REQUEST_INVALID"


# ─── request correlation (1.8) ───────────────────────────
def test_response_echoes_a_generated_request_id() -> None:
    client, _ = _client()
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.headers[REQUEST_ID_HEADER]


def test_supplied_request_id_is_bound_and_echoed() -> None:
    client, orchestrator = _client()
    seen: list[str] = []

    def _capture(request: SystemRequestVO) -> SystemResponseVO:
        """Record the identifier the middleware bound for this call."""
        if request.operation == SystemOperationVO.START_RENDER:
            seen.append(current_request_id())
            return SystemResponseVO(
                operation=request.operation,
                handle=RunHandleVO(
                    run_id=Uuid(value=UUID(RUN_ID)),
                    state=PipelineStage.VALIDATING,
                    input_path=PsdFilePathVO(value="fixture.psd"),
                ),
            )
        return _make_execute_side_effect(config=_config(Path("/non-managed-dir")))(
            request
        )

    orchestrator.execute.side_effect = _capture
    response = client.post(
        "/api/renders",
        json={"input_path": "fixture.psd"},
        headers={REQUEST_ID_HEADER: "trace-me-42"},
    )
    assert response.status_code == 200, response.text
    assert response.headers[REQUEST_ID_HEADER] == "trace-me-42"
    assert seen == ["trace-me-42"]


def test_request_id_is_released_between_calls() -> None:
    client, _ = _client()
    client.get("/api/health", headers={REQUEST_ID_HEADER: "first"})
    assert current_request_id() == ""


# ─── OpenAPI document (1.7) ──────────────────────────────
def test_openapi_json_is_served_with_the_documented_routes() -> None:
    client, _ = _client()
    document = client.get("/openapi.json")
    assert document.status_code == 200
    schema = document.json()
    assert schema["info"]["title"] == "PSD Timelapse API"
    documented = {
        (path, method)
        for path, item in schema["paths"].items()
        for method in item
        if method in {"get", "post"}
    }
    # Exact, not a subset: a route that appears without joining the snapshot is
    # the drift this test exists to catch.
    assert documented == DOCUMENTED_ROUTES, documented ^ DOCUMENTED_ROUTES


def test_openapi_documents_a_typed_body_for_every_json_success(
    tmp_path: Path,
) -> None:
    """No route may answer an untyped 200 (UIUX C-3)."""
    client, _ = _client(tmp_path)
    schema = client.get("/openapi.json").json()
    for path, item in schema["paths"].items():
        for method, operation in item.items():
            if method not in {"get", "post"}:
                continue
            responses = operation["responses"]
            success = responses.get("200")
            assert success is not None, (method, path)
            if "content" not in success:
                continue
            content = success["content"]
            assert (
                "application/json" in content
                or "video/mp4" in content
                or "text/event-stream" in content
            ), (method, path)


def test_openapi_records_the_conflict_and_not_found_statuses(
    tmp_path: Path,
) -> None:
    client, _ = _client(tmp_path)
    schema = client.get("/openapi.json").json()
    assert "409" in schema["paths"]["/api/renders"]["post"]["responses"]
    assert "409" in schema["paths"]["/api/renders/{run_id}/output"]["get"]["responses"]
    assert "404" in schema["paths"]["/api/renders/{run_id}/view"]["get"]["responses"]


def test_openapi_error_envelope_shape_is_documented(tmp_path: Path) -> None:
    client, _ = _client(tmp_path)
    schema = client.get("/openapi.json").json()
    failure = schema["paths"]["/api/renders"]["post"]["responses"]["409"]
    assert "application/json" in failure["content"]
    body = failure["content"]["application/json"]["schema"]
    assert body["title"] == "ErrorResponse", body
    assert body["required"] == ["error"], body
    detail = body["$defs"]["ErrorDetail"]
    assert set(detail["properties"]) == {"code", "message", "stage"}, detail


__all__ = [
    "ALLOW_ANY_OUTPUT_ENV_VAR",
    "DOCUMENTED_ROUTES",
    "RUN_ID",
    "_client",
    "_config",
    "_result",
]
