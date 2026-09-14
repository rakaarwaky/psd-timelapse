"""Composition-root coverage for the local API container wiring.

These tests are the guard that ``POST /api/inspect`` is backed by the real
Scripting aggregate: an un-injected or ``None`` scripting collaborator must
fail here, not degrade a live request.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from modules.api.src.root_api_container import ApiContainer, build_api_feature
from modules.api.src.surface_api_controller import ApiController
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-pants.psd"

EXPECTED_ROUTES = {
    "/api/health",
    "/api/config",
    "/api/renders",
    "/api/inspect",
    "/api/renders/{run_id}",
    "/api/renders/{run_id}/progress",
    "/api/renders/{run_id}/cancel",
    "/api/renders/{run_id}/retry",
    "/api/renders/{run_id}/output",
    "/api/renders/{run_id}/output/meta",
}


@pytest.fixture(scope="module")
def container() -> Iterator[ApiContainer]:
    """Boot the production composition root once for this module."""
    yield ApiContainer()


def test_api_container_boots_without_error(container: ApiContainer) -> None:
    assert isinstance(container.app, FastAPI)
    assert isinstance(container.controller.app, FastAPI)


def test_container_wires_real_system_and_scripting_aggregates(
    container: ApiContainer,
) -> None:
    assert isinstance(container.scripting.orchestrator, ScriptingAggregate)
    assert container.system.orchestrator.get_state().value == "idle"


def test_injected_scripting_validates_the_psd_fixture(container: ApiContainer) -> None:
    client = TestClient(container.app)
    response = client.post("/api/inspect", json={"input_path": str(FIXTURE)})
    assert response.status_code == 200, response.text
    assert response.json()["valid"] is True
    assert response.json()["layers"]


def test_inspect_does_not_mutate_the_wired_controller_state(
    container: ApiContainer,
) -> None:
    client = TestClient(container.app)
    before = container.system.orchestrator.get_state()
    client.post("/api/inspect", json={"input_path": str(FIXTURE)})
    assert container.system.orchestrator.get_state() is before


def test_all_contract_routes_are_registered(container: ApiContainer) -> None:
    paths = {route.path for route in container.app.routes if hasattr(route, "path")}
    assert EXPECTED_ROUTES <= paths, EXPECTED_ROUTES - paths


def test_build_api_feature_exposes_the_asgi_app() -> None:
    feature = build_api_feature()
    assert isinstance(feature["api_app"], FastAPI)
    assert isinstance(feature["api_controller"], ApiController)
    assert isinstance(feature["container"], ApiContainer)
