"""Opt-in bearer/CSRF auth coverage for mutating API routes.

With no token configured (the local loopback default) every mutating route
stays open, so the existing suites keep passing. Once ``PSD_API_AUTH_TOKEN``
is set, inspect/upload/render reject a call that lacks the matching
``Authorization`` header, and ``PSD_API_CSRF_TOKEN`` adds a second factor.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from modules.api.src.surface_api_controller import ApiController
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.system.contract_system_aggregate import (
    ISystemAggregate,
)

REPO_ROOT = Path(__file__).resolve().parents[3]
PSD_FIXTURE = REPO_ROOT / "fixtures" / "sycan-pants.psd"


def _client() -> TestClient:
    controller = ApiController(
        orchestrator=Mock(spec=ISystemAggregate),
        scripting=ScriptingContainer().orchestrator,
    )
    return TestClient(controller.app)


def test_inspect_open_without_configured_token() -> None:
    client = _client()
    response = client.post("/api/inspect", json={"input_path": str(PSD_FIXTURE)})
    assert response.status_code == 200, response.text


def test_inspect_rejected_without_bearer_when_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PSD_API_AUTH_TOKEN", "secret-token")
    client = _client()
    response = client.post("/api/inspect", json={"input_path": str(PSD_FIXTURE)})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INPUT_UNSUPPORTED"


def test_inspect_accepted_with_correct_bearer(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PSD_API_AUTH_TOKEN", "secret-token")
    client = _client()
    response = client.post(
        "/api/inspect",
        json={"input_path": str(PSD_FIXTURE)},
        headers={"Authorization": "Bearer secret-token"},
    )
    assert response.status_code == 200, response.text


def test_inspect_csrf_required_when_configured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("PSD_API_AUTH_TOKEN", "secret-token")
    monkeypatch.setenv("PSD_API_CSRF_TOKEN", "csrf-token")
    client = _client()
    # Bearer present, CSRF missing -> 403.
    response = client.post(
        "/api/inspect",
        json={"input_path": str(PSD_FIXTURE)},
        headers={"Authorization": "Bearer secret-token"},
    )
    assert response.status_code == 403
    # Both present -> 200.
    ok = client.post(
        "/api/inspect",
        json={"input_path": str(PSD_FIXTURE)},
        headers={
            "Authorization": "Bearer secret-token",
            "X-CSRF-Token": "csrf-token",
        },
    )
    assert ok.status_code == 200, ok.text


def test_inspect_parent_traversal_rejected() -> None:
    client = _client()
    response = client.post("/api/inspect", json={"input_path": "../../etc/passwd.psd"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INPUT_UNSUPPORTED"