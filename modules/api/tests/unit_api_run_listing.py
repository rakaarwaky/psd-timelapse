"""Listing endpoint coverage for completed/terminal runs (PR-1).

``GET /api/renders`` must reduce the on-disk JSONL evidence into a newest-first
listing so the Gallery and Queue surfaces can be data-driven. Each test pins one
filesystem shape under the XDG data dir and asserts the transport envelope.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from fastapi.testclient import TestClient

from modules.api.src.surface_api_controller import ApiController
from modules.shared.src.common.taxonomy_common_vo import FilePath, Uuid
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)
from modules.shared.src.system.contract_system_protocol import (
    ISystemConfigurationProtocol,
    ISystemEvidenceProtocol,
    ISystemPipelineProtocol,
    ISystemWorkspaceProtocol,
)
from modules.shared.src.system.taxonomy_system_constant import WorkspaceInitResult
from modules.shared.src.system.taxonomy_system_vo import (
    MessageVO,
    ProgressSnapshotVO,
    RenderRequestVO,
    RunPathsVO,
    SystemConfigVO,
    ToggleVO,
)
from modules.system.src.agent_system_orchestrator import SystemOrchestrator
from modules.system.src.capabilities_system_progress import (
    CapabilitiesSystemProgress,
)


class FakeConfiguration(ISystemConfigurationProtocol):
    """Serve one fixed configuration rooted at a temp XDG data dir."""

    def __init__(self, config: SystemConfigVO) -> None:
        self._config = config

    def load(self) -> SystemConfigVO:
        return self._config


class FakeWorkspace(ISystemWorkspaceProtocol):
    def validate_input(self, request: RenderRequestVO) -> ToggleVO:
        del request
        return ToggleVO(value=True)

    def prepare(self, run_id, request, config):
        del config
        return RunPathsVO(
            run_id=run_id,
            output_path=request.output_path or FilePath(value="/tmp/result.mp4"),
            workspace_path=request.workspace_path or FilePath(value="/tmp/work"),
            log_path=FilePath(value="/tmp/run-evidence.jsonl"),
        )

    def cleanup(self, paths: RunPathsVO, preserve_debug: bool = False) -> ToggleVO:
        del paths, preserve_debug
        return ToggleVO(value=True)

    def init_workspace(self, target_dir: FilePath | None = None) -> WorkspaceInitResult:
        del target_dir
        return {"workspace": "/tmp/.psdtimelapse"}


class FakeEvidence(ISystemEvidenceProtocol):
    def initialize(self, paths: RunPathsVO) -> ToggleVO:
        del paths
        return ToggleVO(value=True)

    def record_progress(self, snapshot: ProgressSnapshotVO) -> ToggleVO:
        del snapshot
        return ToggleVO(value=True)

    def record_error(
        self,
        run_id: Uuid,
        message: MessageVO,
        *,
        code: str = "",
        stage: str = "",
    ) -> ToggleVO:
        del run_id, message, code, stage
        return ToggleVO(value=True)

    def log_path(self, run_id: Uuid) -> FilePath | None:
        del run_id
        return None

    def flush(self, run_id: Uuid) -> ToggleVO:
        del run_id
        return ToggleVO(value=True)


class FakePipeline(ISystemPipelineProtocol):
    @property
    def active(self) -> bool:
        return False

    def render(self, run_id, request, progress_callback):
        raise AssertionError("unused by the listing surface")

    def cancel(self) -> ToggleVO:
        return ToggleVO(value=True)


class FakeScripting(ScriptingAggregate):
    """Deterministic Scripting stand-in; the listing surface never calls it."""

    def execute(self, request):
        raise AssertionError("unused by the listing surface")


def _config(tmp_path: Path) -> SystemConfigVO:
    """Return a configuration whose managed dirs are ``tmp_path``."""
    managed = FilePath(value=str(tmp_path))
    return SystemConfigVO(output_dir=managed, workspace_dir=managed)


def _write_run(
    data_dir: Path,
    run_dir_name: str,
    run_id: str,
    records: list[dict[str, object]],
) -> Path:
    """Create ``<data_dir>/<run_dir_name>/log/<run_id>.jsonl`` and return the file."""
    log_dir = data_dir / run_dir_name / "log"
    log_dir.mkdir(parents=True)
    record_file = log_dir / f"{run_id}.jsonl"
    record_file.write_text(
        "".join(json.dumps(record) + "\n" for record in records),
        encoding="utf-8",
    )
    return record_file


def _client(tmp_path: Path, monkeypatch) -> TestClient:
    """Point the XDG data dir at ``tmp_path`` and wire the API surface.

    ``XDGPaths.data_dir()`` composes ``$XDG_DATA_HOME/psd-timelapse``, so the
    per-run directories live under ``tmp_path / "psd-timelapse"``.
    """
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    orchestrator = SystemOrchestrator(
        configuration=FakeConfiguration(_config(tmp_path)),
        workspace=FakeWorkspace(),
        progress=CapabilitiesSystemProgress(),
        evidence=FakeEvidence(),
        pipeline=FakePipeline(),
    )
    controller = ApiController(orchestrator=orchestrator, scripting=FakeScripting())
    return TestClient(controller.app)


def _data_dir(tmp_path: Path) -> Path:
    """Return the per-run root the orchestrator scans."""
    return tmp_path / "psd-timelapse"


def _record(
    run_id: str,
    status: str,
    duration: float | None = 12.5,
) -> dict[str, object]:
    """Build one RunEvidenceRecordVO-shaped JSONL line."""
    return {
        "timestamp": "2026-08-29T10:51:06+00:00",
        "run_id": run_id,
        "status": status,
        "stage": "encoding",
        "error_code": None,
        "error_detail": None,
        "duration": duration,
        "request_id": "",
    }


def test_empty_output_dir_returns_empty_items(tmp_path: Path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    _data_dir(tmp_path).mkdir(parents=True)
    response = client.get("/api/renders")
    assert response.status_code == 200, response.text
    assert response.json() == {"items": []}


def test_completed_run_is_listed(tmp_path: Path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    run_id = "6f1f2b34-9c1a-4f2e-8a71-0d3b6a2f5c11"
    _write_run(
        _data_dir(tmp_path),
        "sycan-pants-2026-08-29_10h51m06s",
        run_id,
        [
            _record(run_id, "progress", duration=None),
            _record(run_id, "completed", duration=12.5),
        ],
    )
    body = client.get("/api/renders").json()
    assert len(body["items"]) == 1
    item = body["items"][0]
    assert item["run_id"] == run_id
    assert item["state"] == "completed"
    assert item["input_path"] == "sycan-pants.psd"
    assert item["duration_s"] == 12.5


def test_failed_run_is_listed(tmp_path: Path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    run_id = "11111111-2222-3333-4444-555555555555"
    _write_run(
        _data_dir(tmp_path),
        "broken-2026-08-29_10h51m06s",
        run_id,
        [_record(run_id, "failed", duration=3.0)],
    )
    item = client.get("/api/renders").json()["items"][0]
    assert item["run_id"] == run_id
    assert item["state"] == "failed"
    assert item["input_path"] == "broken.psd"
    assert item["duration_s"] == 3.0


def test_cancelled_run_is_listed(tmp_path: Path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    run_id = "22222222-3333-4444-5555-666666666666"
    _write_run(
        _data_dir(tmp_path),
        "cancelled-2026-08-29_10h51m06s",
        run_id,
        [_record(run_id, "cancelled", duration=None)],
    )
    item = client.get("/api/renders").json()["items"][0]
    assert item["run_id"] == run_id
    assert item["state"] == "cancelled"
    assert item["input_path"] == "cancelled.psd"
    assert item["duration_s"] is None


def test_terminal_record_without_duration_reports_null(
    tmp_path: Path, monkeypatch
) -> None:
    client = _client(tmp_path, monkeypatch)
    run_id = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
    record = _record(run_id, "completed", duration=None)
    del record["duration"]
    _write_run(
        _data_dir(tmp_path),
        "nodur-2026-08-29_10h51m06s",
        run_id,
        [record],
    )
    item = client.get("/api/renders").json()["items"][0]
    assert item["run_id"] == run_id
    assert item["state"] == "completed"
    assert item["duration_s"] is None


def test_last_terminal_record_wins(tmp_path: Path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    run_id = "33333333-4444-5555-6666-777777777777"
    _write_run(
        _data_dir(tmp_path),
        "twoterm-2026-08-29_10h51m06s",
        run_id,
        [
            _record(run_id, "failed", duration=1.0),
            _record(run_id, "completed", duration=2.0),
        ],
    )
    item = client.get("/api/renders").json()["items"][0]
    assert item["run_id"] == run_id
    assert item["state"] == "completed"
    assert item["duration_s"] == 2.0


def test_malformed_jsonl_line_is_skipped(tmp_path: Path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    run_id = "44444444-5555-6666-7777-888888888888"
    log_dir = _data_dir(tmp_path) / "partial-2026-08-29_10h51m06s" / "log"
    log_dir.mkdir(parents=True)
    (log_dir / f"{run_id}.jsonl").write_text(
        '{"broken": not-json\n'
        + json.dumps(_record(run_id, "completed", duration=7.0))
        + "\n",
        encoding="utf-8",
    )
    body = client.get("/api/renders").json()
    assert len(body["items"]) == 1
    assert body["items"][0]["run_id"] == run_id
    assert body["items"][0]["state"] == "completed"
    assert body["items"][0]["duration_s"] == 7.0


def test_empty_jsonl_file_is_skipped(tmp_path: Path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    _write_run(
        _data_dir(tmp_path),
        "empty-2026-08-29_10h51m06s",
        "55555555-6666-7777-8888-999999999999",
        [],
    )
    body = client.get("/api/renders").json()
    assert body["items"] == []


def test_non_jsonl_files_are_ignored(tmp_path: Path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    run_id = "66666666-7777-8888-9999-aaaaaaaaaaaa"
    run_dir = _data_dir(tmp_path) / "mixed-2026-08-29_10h51m06s"
    _write_run(
        _data_dir(tmp_path),
        "mixed-2026-08-29_10h51m06s",
        run_id,
        [_record(run_id, "completed", duration=1.0)],
    )
    (run_dir / "log" / "notes.txt").write_text("not a jsonl", encoding="utf-8")
    body = client.get("/api/renders").json()
    assert len(body["items"]) == 1
    assert body["items"][0]["run_id"] == run_id


def test_run_without_terminal_record_is_skipped(tmp_path: Path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    run_id = "99999999-8888-7777-6666-555555555555"
    _write_run(
        _data_dir(tmp_path),
        "interrupted-2026-08-29_10h51m06s",
        run_id,
        [_record(run_id, "progress", duration=None)],
    )
    body = client.get("/api/renders").json()
    assert body["items"] == []


def test_unmatched_run_dir_name_reports_unknown_input(
    tmp_path: Path, monkeypatch
) -> None:
    client = _client(tmp_path, monkeypatch)
    run_id = "abcdefab-cdef-abcd-efab-cdefabcdefab"
    _write_run(
        _data_dir(tmp_path),
        "no-timestamp-here",
        run_id,
        [_record(run_id, "completed", duration=1.0)],
    )
    item = client.get("/api/renders").json()["items"][0]
    assert item["run_id"] == run_id
    assert item["input_path"] == "unknown"
    assert item["state"] == "completed"
    assert item["duration_s"] == 1.0


def test_runs_are_listed_newest_first(tmp_path: Path, monkeypatch) -> None:
    client = _client(tmp_path, monkeypatch)
    data_dir = _data_dir(tmp_path)
    older = "aaaaaaaa-0000-0000-0000-000000000001"
    newer = "bbbbbbbb-0000-0000-0000-000000000002"
    older_file = _write_run(
        data_dir,
        "old-2026-08-29_10h51m06s",
        older,
        [_record(older, "completed", duration=1.0)],
    )
    newer_file = _write_run(
        data_dir,
        "new-2026-08-29_10h51m06s",
        newer,
        [_record(newer, "completed", duration=2.0)],
    )
    # Force a deterministic newest-first order via mtime.
    os.utime(older_file, (1_000_000, 1_000_000))
    os.utime(newer_file, (2_000_000, 2_000_000))
    items = client.get("/api/renders").json()["items"]
    assert [item["run_id"] for item in items] == [newer, older]


def test_missing_output_dir_returns_empty_items(tmp_path: Path, monkeypatch) -> None:
    # No ``psd-timelapse`` directory is created under ``tmp_path``.
    client = _client(tmp_path, monkeypatch)
    response = client.get("/api/renders")
    assert response.status_code == 200
    assert response.json() == {"items": []}


__all__ = [
    "FakeConfiguration",
    "FakeEvidence",
    "FakePipeline",
    "FakeScripting",
    "FakeWorkspace",
]
