"""Unit tests for the DebugOrchestrator agent's wiring and dispatch.

AES405: the agent holds the injected protocol subsystems and dispatches
the request verb to the composition capability. Test doubles only — no
real rasterization, no filesystem work.
"""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from modules.debug.src.agent_debug_orchestrator import DebugOrchestrator
from modules.debug.src.contract_debug_aggregate import DebugAggregate
from modules.debug.src.taxonomy_debug_vo import (
    DebugOperationVO,
    DebugRequestVO,
    DebugResponseVO,
    DebugSubdirVO,
)


def _capability() -> MagicMock:
    return MagicMock(spec_set=["execute"])


def _orchestrator() -> DebugOrchestrator:
    capability = _capability()
    scripting = MagicMock()
    animator = MagicMock()
    return DebugOrchestrator(
        capability=capability, scripting=scripting, animator=animator
    )


def test_orchestrator_holds_the_three_injected_subsystems() -> None:
    capability = _capability()
    scripting = MagicMock(name="scripting")
    animator = MagicMock(name="animator")
    orchestrator = DebugOrchestrator(
        capability=capability, scripting=scripting, animator=animator
    )

    assert orchestrator.capability is capability
    assert orchestrator.scripting is scripting
    assert orchestrator.animator is animator


def test_orchestrator_is_a_debug_aggregate() -> None:
    assert isinstance(_orchestrator(), DebugAggregate)


def test_orchestrator_execute_dispatches_to_the_capability() -> None:
    orchestrator = _orchestrator()
    expected = DebugResponseVO(
        operation=DebugOperationVO.RESOLVE_DEBUG_DIR,
    )
    orchestrator.capability.execute.return_value = expected
    request = DebugRequestVO(
        operation=DebugOperationVO.RESOLVE_DEBUG_DIR,
        subdir=DebugSubdirVO(value="ui-demo"),
    )

    response = orchestrator.execute(request)

    assert response is expected
    orchestrator.capability.execute.assert_called_once_with(request)


def test_orchestrator_execute_honours_every_operation_verb() -> None:
    orchestrator = _orchestrator()
    for operation in DebugOperationVO:
        orchestrator.capability.execute.reset_mock()
        orchestrator.capability.execute.return_value = DebugResponseVO(
            operation=operation
        )
        request = DebugRequestVO(operation=operation)
        response = orchestrator.execute(request)
        assert response.operation is operation
        orchestrator.capability.execute.assert_called_once_with(request)


def test_orchestrator_repr_is_stable() -> None:
    assert repr(_orchestrator()) == "DebugOrchestrator()"


def test_orchestrator_execute_propagates_capability_errors() -> None:
    orchestrator = _orchestrator()
    orchestrator.capability.execute.side_effect = ValueError("boom")
    with pytest.raises(ValueError, match="boom"):
        orchestrator.execute(DebugRequestVO(operation=DebugOperationVO.RUN_INSPECT))
