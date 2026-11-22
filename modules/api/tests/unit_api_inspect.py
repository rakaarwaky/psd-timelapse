"""FR-002 coverage for ``POST /api/inspect`` on the local API surface.

The valid-input case runs the real Scripting aggregate against the repository
PSD fixture so the transport is proven against production validation, not a
stand-in. Failure cases use controlled doubles to pin the error envelope.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from unit_api_support_envelope import envelope as _envelope

from modules.api.src.surface_api_controller import ApiController
from modules.scripting.src.root_scripting_container import ScriptingContainer
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerClassificationVO,
    LayerId,
    LayerVO,
    PsdInfoVO,
    RevealStyleVO,
    ScriptingOperationVO,
    ScriptingRequestVO,
    ScriptingResponseVO,
)
from modules.shared.src.system.contract_system_aggregate import (
    ISystemAggregate,
)
from modules.shared.src.system.taxonomy_system_vo import (
    SystemOperationVO,
    SystemRequestVO,
    SystemResponseVO,
)

FIXTURE = Path(__file__).resolve().parents[3] / "fixtures" / "sycan-pants.psd"


@pytest.fixture(scope="module")
def production_scripting() -> Iterator[ScriptingAggregate]:
    """Build the real Scripting aggregate once for the fixture-backed tests."""
    yield ScriptingContainer().orchestrator


def _client(
    scripting: ScriptingAggregate | Mock, orchestrator: Mock | None = None
) -> TestClient:
    controller = ApiController(
        orchestrator=orchestrator or Mock(spec=ISystemAggregate),
        scripting=scripting,
    )
    return TestClient(controller.app)


def test_fixture_is_available() -> None:
    assert FIXTURE.is_file(), f"missing PSD fixture: {FIXTURE}"


def test_inspect_valid_fixture_returns_layer_summary(
    production_scripting: ScriptingAggregate,
) -> None:
    client = _client(production_scripting)
    response = client.post("/api/inspect", json={"input_path": str(FIXTURE)})
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["valid"] is True
    summary = body["summary"]
    assert summary["has_layers"] is True
    assert summary["width"] == 1500
    assert summary["height"] == 1500
    assert summary["layer_count"] > 0
    assert summary["top_level_count"] > 0
    assert body["layer_count"] == len(body["layers"])
    assert body["layers"], "layer summary must be non-empty"


def test_inspect_layer_entries_carry_name_classification_and_bounds(
    production_scripting: ScriptingAggregate,
) -> None:
    client = _client(production_scripting)
    layers = client.post("/api/inspect", json={"input_path": str(FIXTURE)}).json()[
        "layers"
    ]
    assert set(layers[0]) == {
        "name",
        "classification",
        "reveal_style",
        "bounds",
        "visible",
    }
    assert layers[0]["name"] == "pants"
    assert layers[0]["classification"]
    assert set(layers[0]["bounds"]) == {"x", "y", "width", "height"}


def test_inspect_does_not_start_a_render(
    production_scripting: ScriptingAggregate,
) -> None:
    orchestrator = Mock(spec=ISystemAggregate)
    orchestrator.execute.return_value = SystemResponseVO(
        operation=SystemOperationVO.GET_STATE, state=PipelineStage.IDLE
    )
    client = _client(production_scripting, orchestrator)
    orchestrator.execute(
        SystemRequestVO(operation=SystemOperationVO.GET_STATE)
    )
    assert (
        client.post("/api/inspect", json={"input_path": str(FIXTURE)}).status_code
        == 200
    )
    # Verify execute was called for state check, not for start_render
    execute_calls = orchestrator.execute.call_args_list
    assert all(
        call.args[0].operation != SystemOperationVO.START_RENDER
        for call in execute_calls
    )


def test_inspect_missing_file_returns_structured_error() -> None:
    scripting = Mock(spec=ScriptingAggregate)
    client = _client(scripting)
    missing = Path("definitely-missing.psd")
    response = client.post("/api/inspect", json={"input_path": str(missing)})
    assert response.status_code == 400
    error = _envelope(response.json())
    assert error["code"] == "INPUT_MISSING"
    assert error["stage"] == PipelineStage.VALIDATING.value
    assert str(missing) in error["message"]
    scripting.execute.assert_not_called()


def test_inspect_non_psd_extension_returns_structured_error(tmp_path: Path) -> None:
    scripting = Mock(spec=ScriptingAggregate)
    client = _client(scripting)
    not_a_psd = tmp_path / "notes.txt"
    not_a_psd.write_text("not a photoshop document", encoding="utf-8")
    response = client.post("/api/inspect", json={"input_path": str(not_a_psd)})
    assert response.status_code == 400
    error = _envelope(response.json())
    assert error["code"] == "INPUT_UNSUPPORTED"
    assert error["stage"] == PipelineStage.VALIDATING.value
    scripting.execute.assert_not_called()


def test_inspect_accepts_uppercase_psd_extension(tmp_path: Path) -> None:
    scripting = Mock(spec=ScriptingAggregate)
    scripting.execute.side_effect = [
        ScriptingResponseVO(
            operation=ScriptingOperationVO.VALIDATE_PSD,
            psd_info=PsdInfoVO(
                has_layers=True, width=4, height=4, layer_count=1, top_level_count=1
            ),
        ),
        ScriptingResponseVO(
            operation=ScriptingOperationVO.PARSE_PSD,
            layers=[LayerVO(layer_id=LayerId(value="1"), name="Sheet 1")],
        ),
        ScriptingResponseVO(
            operation=ScriptingOperationVO.CLASSIFY_LAYERS,
            classifications=[
                LayerClassificationVO(
                    category="background", reveal_style=RevealStyleVO.NONE
                )
            ],
        ),
    ]
    upper = tmp_path / "ARTWORK.PSD"
    upper.write_bytes(b"%PDSP")
    client = _client(scripting)
    response = client.post("/api/inspect", json={"input_path": str(upper)})
    assert response.status_code == 200, response.text
    assert response.json()["layers"][0]["classification"] == "background"


def test_inspect_corrupt_document_maps_validation_failure(tmp_path: Path) -> None:
    scripting = Mock(spec=ScriptingAggregate)
    scripting.execute.side_effect = ValueError("corrupt layer records")
    corrupt = tmp_path / "broken.psd"
    corrupt.write_bytes(b"garbage")
    client = _client(scripting)
    response = client.post("/api/inspect", json={"input_path": str(corrupt)})
    assert response.status_code == 400
    error = _envelope(response.json())
    assert error["code"] == "VALIDATION_FAILED"
    assert "corrupt layer records" in error["message"]
    assert "Traceback" not in response.text


def test_inspect_unreadable_document_maps_input_missing(tmp_path: Path) -> None:
    scripting = Mock(spec=ScriptingAggregate)
    scripting.execute.side_effect = OSError("permission denied")
    locked = tmp_path / "locked.psd"
    locked.write_bytes(b"%PDSP")
    client = _client(scripting)
    response = client.post("/api/inspect", json={"input_path": str(locked)})
    assert response.status_code == 400
    assert _envelope(response.json())["code"] == "INPUT_MISSING"


def test_inspect_malformed_body_returns_validation_envelope() -> None:
    client = _client(Mock(spec=ScriptingAggregate))
    response = client.post("/api/inspect", json={})
    assert response.status_code == 400
    error = _envelope(response.json())
    assert error["code"] == "REQUEST_INVALID"
    assert error["stage"] is None


def test_inspect_reports_declared_paths_only_after_validation(tmp_path: Path) -> None:
    scripting = Mock(spec=ScriptingAggregate)
    scripting.execute.side_effect = [
        ScriptingResponseVO(
            operation=ScriptingOperationVO.VALIDATE_PSD,
            psd_info=PsdInfoVO(has_layers=False),
        ),
        ScriptingResponseVO(operation=ScriptingOperationVO.PARSE_PSD, layers=[]),
        ScriptingResponseVO(
            operation=ScriptingOperationVO.CLASSIFY_LAYERS, classifications=[]
        ),
    ]
    empty = tmp_path / "empty.psd"
    empty.write_bytes(b"%PDSP")
    client = _client(scripting)
    body = client.post("/api/inspect", json={"input_path": str(empty)}).json()
    assert body["valid"] is True
    assert body["layer_count"] == 0
    assert body["layers"] == []
    first_call = scripting.execute.call_args_list[0].args[0]
    assert isinstance(first_call, ScriptingRequestVO)
