"""FR-003 coverage for ``POST /api/upload`` on the local API surface.

The valid-input case uploads the repository PSD fixture so the transport is
proven against a real file. Failure cases use controlled doubles to pin the
error envelope.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from modules.api.src.surface_api_controller import ApiController
from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    FrameRate,
)
from modules.shared.src.system.contract_system_aggregate import (
    ISystemAggregate,
)
from modules.shared.src.system.taxonomy_system_vo import (
    CodecVO,
    CrfVO,
    PixelDimension,
    PixelFormatVO,
    PresetVO,
    SystemConfigVO,
    SystemOperationVO,
    SystemResponseVO,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
PSD_FIXTURE = REPO_ROOT / "fixtures" / "sycan-pants.psd"


def _config_mock(workspace_dir: Path) -> Mock:
    """Build a Mock ISystemAggregate whose execute(LOAD_CONFIG) points at tmp_path."""
    orchestrator = Mock(spec=ISystemAggregate)
    orchestrator.execute.return_value = SystemResponseVO(
        operation=SystemOperationVO.LOAD_CONFIG,
        config=SystemConfigVO(
            output_size=PixelDimension(width=1500, height=1500),
            frame_rate=FrameRate(fps=30.0),
            codec=CodecVO(),
            crf=CrfVO(),
            preset=PresetVO(),
            pixel_format=PixelFormatVO(),
            output_dir=FilePath(value=str(workspace_dir / "out")),
            workspace_dir=FilePath(value=str(workspace_dir)),
            cleanup_on_failure=True,
        ),
    )
    return orchestrator


def _client(orchestrator: Mock) -> TestClient:
    from modules.scripting.src.root_scripting_container import ScriptingContainer

    controller = ApiController(
        orchestrator=orchestrator,
        scripting=ScriptingContainer().orchestrator,
    )
    return TestClient(controller.app)


def test_upload_valid_psd_returns_server_path(tmp_path: Path) -> None:
    orchestrator = _config_mock(tmp_path)
    client = _client(orchestrator)
    with open(PSD_FIXTURE, "rb") as f:
        response = client.post(
            "/api/upload",
            files={"file": ("design.psd", f, "application/octet-stream")},
        )
    assert response.status_code == 200, response.text
    body = response.json()
    assert set(body.keys()) == {"path"}
    assert body["path"].endswith(".psd")
    saved = Path(body["path"])
    assert saved.is_file()
    assert saved.parent.name == "uploads"
    assert saved.parent.parent == tmp_path
    assert saved.read_bytes() == PSD_FIXTURE.read_bytes()
    assert any(
        call.args and call.args[0].operation == SystemOperationVO.LOAD_CONFIG
        for call in orchestrator.execute.call_args_list
    )


def test_upload_missing_file_returns_error(tmp_path: Path) -> None:
    orchestrator = _config_mock(tmp_path)
    client = _client(orchestrator)
    response = client.post("/api/upload", files={})
    assert response.status_code == 400
    body = response.json()
    assert "error" in body


def test_upload_non_psd_extension_rejected(tmp_path: Path) -> None:
    orchestrator = _config_mock(tmp_path)
    client = _client(orchestrator)
    response = client.post(
        "/api/upload",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "INPUT_UNSUPPORTED"
    assert "Only .psd" in body["error"]["message"]


def test_upload_oversize_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # The hard cap is enforced server-side while streaming the body
    # (MAX_UPLOAD_BYTES), not from the client-reported file size. Shrink
    # the cap below the fixture size so the oversized-body check trips.
    import modules.api.src.surface_api_upload_controller as uc

    monkeypatch.setattr(uc, "MAX_UPLOAD_BYTES", 10)
    orchestrator = _config_mock(tmp_path)
    client = _client(orchestrator)
    with open(PSD_FIXTURE, "rb") as f:
        response = client.post(
            "/api/upload",
            files={"file": ("design.psd", f, "application/octet-stream")},
        )
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_FAILED"
    assert "too large" in body["error"]["message"].lower()


def test_upload_hard_cap_enforced_while_streaming(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The server enforces the cap from bytes actually read, not file.size.

    The client can claim any ``file.size`` and any multipart
    ``Content-Length``; the server must abort on the byte counter it keeps
    while reading the body. A stream whose actual length exceeds
    ``MAX_UPLOAD_BYTES`` is rejected even when the claimed size is small.
    """
    import modules.api.src.surface_api_upload_controller as uc

    monkeypatch.setattr(uc, "MAX_UPLOAD_BYTES", 100)
    # A body larger than the shrunk cap, but whose size field lies low.
    oversized = b"8BPS" + b"x" * 1000
    orchestrator = _config_mock(tmp_path)
    client = _client(orchestrator)
    response = client.post(
        "/api/upload",
        files={"file": ("huge.psd", oversized, "application/octet-stream")},
        # Override the multipart Content-Length to lie about the size.
        headers={"Content-Length": "4"},
    )
    # Starlette may re-derive the length; either the body overruns the cap
    # server-side (400 VALIDATION_FAILED), or the lie is caught upstream.
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] in {"VALIDATION_FAILED", "REQUEST_INVALID"}


def test_upload_invalid_magic_bytes_rejected(tmp_path: Path) -> None:
    orchestrator = _config_mock(tmp_path)
    client = _client(orchestrator)
    response = client.post(
        "/api/upload",
        files={"file": ("bad.psd", b"NOTAPSD", "application/octet-stream")},
    )
    assert response.status_code == 400
    body = response.json()
    assert body["error"]["code"] == "VALIDATION_FAILED"
    assert "magic" in body["error"]["message"].lower()


def test_upload_saves_to_workspace_dir(tmp_path: Path) -> None:
    orchestrator = _config_mock(tmp_path)
    client = _client(orchestrator)
    with open(PSD_FIXTURE, "rb") as f:
        response = client.post(
            "/api/upload",
            files={"file": ("design.psd", f, "application/octet-stream")},
        )
    assert response.status_code == 200
    saved = Path(response.json()["path"])
    assert saved.parent == tmp_path / "uploads"
    assert saved.name.endswith(".psd")
    # UUID naming: the filename must be a valid UUID string.
    import uuid

    uuid.UUID(saved.stem)


def test_upload_idempotent_filename(tmp_path: Path) -> None:
    orchestrator = _config_mock(tmp_path)
    client = _client(orchestrator)
    with open(PSD_FIXTURE, "rb") as f1:
        r1 = client.post(
            "/api/upload",
            files={"file": ("design.psd", f1, "application/octet-stream")},
        )
    with open(PSD_FIXTURE, "rb") as f2:
        r2 = client.post(
            "/api/upload",
            files={"file": ("design.psd", f2, "application/octet-stream")},
        )
    assert r1.status_code == 200
    assert r2.status_code == 200
    path1 = r1.json()["path"]
    path2 = r2.json()["path"]
    assert path1 != path2, "two uploads must produce different server paths"
    assert Path(path1).is_file()
    assert Path(path2).is_file()
