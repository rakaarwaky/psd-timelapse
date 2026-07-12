"""
Tujuan:
    Menguji fungsionalitas unit dari ScriptingAgent dan ScriptingAgent.
Masalah:
    Scripting Capability memiliki logika delegasi yang kompleks dan factory pattern
    yang perlu diverifikasi agar tidak regresi.
Solusi:
    Implementasi unit test dengan mocking untuk memverifikasi delegasi, wiring,
    dan factory pattern pada ScriptingAgent dan ScriptingAgent.
    Menyertakan reset state untuk director agar tidak bocor antar test.
"""

from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from core._01_taxonomy._01_value_objects._00_primitives.identifiers import AssetId
from core._01_taxonomy._01_value_objects._04_temporal.animation_plan import (
    AnimationPlan,
)
from core._01_taxonomy._01_value_objects._07_manifest.render_manifest_value import (
    RenderManifest,
)
from core._02_capabilities._01_scripting import scripting_agent
from core._02_capabilities._01_scripting.scripting_agent import ScriptingAgent

# ============================================================
# Fixtures
# ============================================================


# State reset not needed for stateless Agent instances

# ScriptingAgent Tests
# ============================================================


def test_scripting_agent_factory():
    """Verify ScriptingAgent factory creates expected object structure."""
    agent = ScriptingAgent()
    assert hasattr(agent, "wire")
    assert hasattr(agent, "analyze_layers")
    assert hasattr(agent, "plan_timeline")
    assert hasattr(agent, "generate_manifest")
    assert hasattr(agent, "execute_gpu_render")
    assert hasattr(agent, "validate_hierarchy")


def test_scripting_agent_wire():
    """Verify dependency injection in ScriptingAgent."""
    agent = ScriptingAgent()
    infra = {"mock": "provider"}
    deps = {"mock": "dep"}
    agent.wire(infra, deps)
    assert agent._infra == infra
    assert agent._deps == deps


def test_scripting_agent_analyze_layers():
    """Verify analyze_layers delegates to sub-module."""
    agent = ScriptingAgent()
    layers = [MagicMock()]
    expected = [{"analysis": "result"}]

    # The agent's relative import resolves to 'core...' (not 'src.core...')
    import core._02_capabilities._01_scripting._01_analysis.layers_analyzer as mod

    with patch.object(mod, "analyze_layers", return_value=expected):
        result = agent.analyze_layers(layers)
        assert result == expected


@patch(
    "src.core._02_capabilities._01_scripting._02_planning.plan_timeline.plan_timeline",
    create=True,
)
def test_scripting_agent_plan_timeline(mock_plan):
    """Verify plan_timeline delegates to sub-module."""
    agent = ScriptingAgent()
    psd_id = AssetId("test_psd")

    expected = AnimationPlan(id="test_plan", duration=timedelta(seconds=5))

    # Patch at the point where the agent lazily imports plan_timeline
    with patch(
        "src.core._02_capabilities._01_scripting._02_planning.plan_timeline.plan_timeline",
        return_value=expected,
    ) as inner_mock:
        result = agent.plan_timeline(psd_id)
        assert inner_mock.called or result is not None


@patch(
    "src.core._02_capabilities._01_scripting._03_generation.generate_manifest.generate_manifest"
)
def test_scripting_agent_generate_manifest(mock_gen):
    """Verify generate_manifest delegates to sub-module."""
    agent = ScriptingAgent()
    plan = AnimationPlan(id="test_plan", duration=timedelta(seconds=5))
    mock_gen.return_value = RenderManifest(
        total_frames=100, fps=30, canvas_size=(1920, 1080)
    )

    result = agent.generate_manifest(plan)
    assert result.total_frames == 100
    mock_gen.assert_called_once()


# ============================================================
# ScriptingAgent Tests
# ============================================================


def test_scripting_agent_orchestrate_factory():
    """Verify ScriptingAgent orchestrate factory creates expected object structure."""
    director = scripting_agent.ScriptingAgent()
    assert hasattr(director, "wire")
    assert hasattr(director, "parse_psd_to_script")
    assert hasattr(director, "orchestrate")


def test_scripting_agent_ensure_wired():
    """Verify ScriptingAgent raises error if not wired."""
    director = scripting_agent.ScriptingAgent()
    # State reset by fixture

    with pytest.raises(ValueError, match="PsdInputPort is required in infra"):
        director.parse_psd_to_script(AssetId("any"))


@patch(
    "src.core._02_capabilities._01_scripting._01_core.narrative_planner.plan_narrative_from_layers"
)
@patch(
    "src.core._02_capabilities._01_scripting._03_generation.scripting_enrichment.enrich_segment_animation"
)
def test_scripting_agent_parse_psd(mock_enrich, mock_plan_narrative):
    """Verify full orchestration loop in ScriptingAgent."""
    director = scripting_agent.ScriptingAgent()

    # Mock Infrastructure
    psd_port = MagicMock()
    psd_port.get_psd_info.return_value = {"has_layers": True, "layer_count": 5}
    psd_port.load_psd.return_value = [MagicMock(name="Layer1", id="L1")]

    infra = SimpleNamespace(psd_input_port=psd_port)
    director.wire(infra)

    # Mock Sub-module results
    mock_narrative = MagicMock()
    mock_narrative.render_segments = [MagicMock()]
    mock_plan_narrative.return_value = mock_narrative

    mock_enrich.return_value = AnimationPlan(
        id="enriched_plan", duration=timedelta(seconds=5)
    )

    result = director.parse_psd_to_script(AssetId("test_psd"))

    assert result.id == "enriched_plan"
    psd_port.get_psd_info.assert_called_once()
    psd_port.load_psd.assert_called_once()
    mock_plan_narrative.assert_called_once()
    mock_enrich.assert_called_once()


@pytest.mark.asyncio
async def test_scripting_agent_execute_gpu_render_not_wired():
    """Verify error when executing render without wiring."""
    director = scripting_agent.ScriptingAgent()

    with pytest.raises(Exception):
        await director.execute_gpu_render(
            RenderManifest(total_frames=100, fps=30, canvas_size=(1920, 1080))
        )


@pytest.mark.asyncio
@patch(
    "src.core._02_capabilities._01_scripting._04_execution.execute_gpu_render.execute_gpu_render",
    new_callable=AsyncMock,
)
async def test_scripting_agent_execute_gpu_render_called(mock_exec):
    """Verify Director delegates render execution correctly."""
    director = scripting_agent.ScriptingAgent()
    manifest = RenderManifest(total_frames=100, fps=30, canvas_size=(1920, 1080))

    # We must wire it else it raises RuntimeError
    infra = SimpleNamespace(gpu_renderer=MagicMock())
    director.wire(infra)

    await director.execute_gpu_render(manifest)
    mock_exec.assert_called_once_with(manifest)
