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
from modules.api.src.utility_common_auth import hash_password
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.system.src.contract_system_aggregate import (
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
    assert response.json()["error"]["code"] == "REQUEST_INVALID"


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


def test_cross_origin_rejected_even_with_valid_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A valid token from a cross-origin caller is refused (CSRF defence).

    Even with the correct bearer token, an ``Origin`` header that is not
    loopback signals a browser call from another site, so the server answers
    403 rather than trusting the token alone.
    """
    monkeypatch.setenv("PSD_API_AUTH_TOKEN", "secret-token")
    client = _client()
    response = client.post(
        "/api/inspect",
        json={"input_path": str(PSD_FIXTURE)},
        headers={
            "Authorization": "Bearer secret-token",
            "Origin": "https://evil.example.com",
        },
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "REQUEST_INVALID"


def test_cross_origin_referer_rejected_without_origin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A cross-origin Referer alone (no Origin) is also refused."""
    monkeypatch.setenv("PSD_API_AUTH_TOKEN", "secret-token")
    client = _client()
    response = client.post(
        "/api/inspect",
        json={"input_path": str(PSD_FIXTURE)},
        headers={
            "Authorization": "Bearer secret-token",
            "Referer": "https://evil.example.com/form",
        },
    )
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "REQUEST_INVALID"


def test_loopback_origin_accepted_with_valid_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A loopback Origin with the correct token keeps working."""
    monkeypatch.setenv("PSD_API_AUTH_TOKEN", "secret-token")
    client = _client()
    response = client.post(
        "/api/inspect",
        json={"input_path": str(PSD_FIXTURE)},
        headers={
            "Authorization": "Bearer secret-token",
            "Origin": "http://localhost:5173",
        },
    )
    assert response.status_code == 200, response.text


def test_no_origin_header_accepted_with_valid_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A CLI/script caller sends no Origin; it passes with a valid token."""
    monkeypatch.setenv("PSD_API_AUTH_TOKEN", "secret-token")
    client = _client()
    response = client.post(
        "/api/inspect",
        json={"input_path": str(PSD_FIXTURE)},
        headers={"Authorization": "Bearer secret-token"},
    )
    assert response.status_code == 200, response.text


def test_origin_check_inert_when_auth_disabled() -> None:
    """With no token configured the origin check is a no-op (local profile)."""
    client = _client()
    response = client.post(
        "/api/inspect",
        json={"input_path": str(PSD_FIXTURE)},
        headers={"Origin": "https://evil.example.com"},
    )
    assert response.status_code == 200, response.text


# ── Login endpoint ──────────────────────────────────────────────────


def test_login_missing_env_vars_returns_clear_error() -> None:
    """Login without PSD_AUTH_USERNAME / PSD_AUTH_PASSWORD_HASH → 400."""
    client = _client()
    response = client.post(
        "/api/auth/login", json={"username": "admin", "password": "x"}
    )
    assert response.status_code == 400
    assert "not configured" in response.json()["error"]["message"]


def test_login_success_returns_bearer_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Correct username + password returns the configured bearer token."""
    monkeypatch.setenv("PSD_AUTH_USERNAME", "admin")
    monkeypatch.setenv("PSD_AUTH_PASSWORD_HASH", hash_password("s3cret"))
    monkeypatch.setenv("PSD_API_AUTH_TOKEN", "session-token")
    client = _client()
    response = client.post(
        "/api/auth/login", json={"username": "admin", "password": "s3cret"}
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["token"] == "session-token"
    assert body["token_type"] == "bearer"


def test_login_wrong_password_returns_401(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Wrong password → 401 even when username is correct."""
    monkeypatch.setenv("PSD_AUTH_USERNAME", "admin")
    monkeypatch.setenv("PSD_AUTH_PASSWORD_HASH", hash_password("s3cret"))
    monkeypatch.setenv("PSD_API_AUTH_TOKEN", "session-token")
    client = _client()
    response = client.post(
        "/api/auth/login", json={"username": "admin", "password": "wrong"}
    )
    assert response.status_code == 401
    assert "Invalid" in response.json()["error"]["message"]


def test_login_wrong_username_returns_401(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Wrong username → 401 even when password is correct."""
    monkeypatch.setenv("PSD_AUTH_USERNAME", "admin")
    monkeypatch.setenv("PSD_AUTH_PASSWORD_HASH", hash_password("s3cret"))
    monkeypatch.setenv("PSD_API_AUTH_TOKEN", "session-token")
    client = _client()
    response = client.post(
        "/api/auth/login", json={"username": "intruder", "password": "s3cret"}
    )
    assert response.status_code == 401
    assert "Invalid" in response.json()["error"]["message"]


def test_login_does_not_require_bearer_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Login is public: no Authorization header needed even when auth is on."""
    monkeypatch.setenv("PSD_AUTH_USERNAME", "admin")
    monkeypatch.setenv("PSD_AUTH_PASSWORD_HASH", hash_password("s3cret"))
    monkeypatch.setenv("PSD_API_AUTH_TOKEN", "session-token")
    client = _client()
    # No Authorization header — login must still succeed.
    response = client.post(
        "/api/auth/login", json={"username": "admin", "password": "s3cret"}
    )
    assert response.status_code == 200, response.text
