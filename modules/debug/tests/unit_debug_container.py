"""Wiring tests for the DebugContainer composition root.

Asserts the container exposes every injected subsystem as the real
concrete types and that the orchestrator is the aggregate entry point.
No rendering, no filesystem work.
"""

from __future__ import annotations

from modules.debug.src.capabilities_debug_composition import DebugAggregateImpl
from modules.debug.src.capabilities_debug_inspection import (
    CapabilitiesDebugInspection,
)
from modules.debug.src.root_debug_container import DebugContainer, build_debug_feature


def test_container_wires_inspection_with_the_software_rasterizer() -> None:
    container = DebugContainer()
    assert isinstance(container.inspection, CapabilitiesDebugInspection)


def test_container_wires_the_composition_capability() -> None:
    container = DebugContainer()
    assert isinstance(container.capability, DebugAggregateImpl)


def test_container_exposes_aggregate_entry_point() -> None:
    container = DebugContainer()
    assert container.orchestrator is container.debug_aggregate
    assert container.orchestrator.capability is container.capability


def test_container_exposes_injected_aggregates() -> None:
    container = DebugContainer()
    assert container.scripting is not None
    assert container.animator is not None


def test_container_honours_injected_aggregates() -> None:
    container = DebugContainer()
    injected_scripting = container.scripting
    custom = DebugContainer(scripting=injected_scripting, animator=container.animator)
    assert custom.scripting is injected_scripting
    assert custom.animator is container.animator


def test_build_debug_feature_returns_the_graph() -> None:
    graph = build_debug_feature()
    assert set(graph) == {"capability", "debug_orchestrator", "container"}
    container = graph["container"]
    assert graph["capability"] is container.capability
    assert graph["debug_orchestrator"] is container.orchestrator
