"""Contract tests for the debug member import surface.

Verifies that modules import from the expected paths, DebugOrchestrator is
a subclass of DebugAggregate, and CapabilitiesDebugInspection conforms to
IDebugInspectionProtocol. No rendering, no filesystem."""
from __future__ import annotations

import importlib
from types import ModuleType

from modules.debug.src.agent_debug_orchestrator import DebugOrchestrator
from modules.debug.src.capabilities_debug_inspection import (
    CapabilitiesDebugInspection,
)
from modules.debug.src.contract_debug_aggregate import DebugAggregate
from modules.debug.src.contract_debug_protocol import IDebugInspectionProtocol


def test_debug_orchestrator_is_subclass_of_debug_aggregate() -> None:
    assert issubclass(DebugOrchestrator, DebugAggregate)


def test_capabilities_debug_inspection_implements_protocol() -> None:
    assert issubclass(CapabilitiesDebugInspection, IDebugInspectionProtocol)


def test_modules_import_from_expected_paths() -> None:
    """Smoke that every debug member module resolves without import errors."""
    module_names = [
        "modules.debug.src.agent_debug_orchestrator",
        "modules.debug.src.capabilities_debug_composition",
        "modules.debug.src.capabilities_debug_inspection",
        "modules.debug.src.contract_debug_aggregate",
        "modules.debug.src.contract_debug_protocol",
        "modules.debug.src.taxonomy_debug_vo",
        "modules.debug.src.utility_debug_visualizer",
    ]
    for name in module_names:
        mod: ModuleType = importlib.import_module(name)
        assert mod is not None


def test_debug_orchestrator_injects_three_subsystems() -> None:
    from unittest.mock import MagicMock

    capability = MagicMock()
    scripting = MagicMock()
    animator = MagicMock()
    orchestrator = DebugOrchestrator(
        capability=capability, scripting=scripting, animator=animator
    )

    assert orchestrator.capability is capability
    assert orchestrator.scripting is scripting
    assert orchestrator.animator is animator
