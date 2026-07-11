"""Unit tests for capabilities_narrative_pipeline."""

import pytest

from modules.scripting.src.contract_scripting_protocol import (
    SimulationMode,
    NarrativePerspective,
    ClassificationResult,
    LayerEntity,
    RevealStyle,
)
from modules.shared.src.common.taxonomy_common_vo import LayerId


@pytest.fixture
def layers():
    return [
        LayerEntity(id=LayerId(f"layer_{i}"), name=f"Layer {i}")
        for i in range(5)
    ]


@pytest.fixture
def classifications():
    return {
        "layer_0": ClassificationResult(
            category="Background",
            reveal_style=RevealStyle.NONE,
            reason="Background layer",
        ),
        "layer_1": ClassificationResult(
            category="Subject",
            reveal_style=RevealStyle.DRAG,
            reason="Main subject",
        ),
    }


class TestResolveLegacyNarrativeMode:
    def test_simulation_mode_passthrough(self):
        from modules.scripting.src.capabilities_narrative_pipeline import resolve_legacy_narrative_mode

        result = resolve_legacy_narrative_mode(SimulationMode.ORGANIC_SESSION)
        assert result == SimulationMode.ORGANIC_SESSION

    def test_string_alias_organic(self):
        from modules.scripting.src.capabilities_narrative_pipeline import resolve_legacy_narrative_mode

        result = resolve_legacy_narrative_mode("organic")
        assert result == SimulationMode.ORGANIC_SESSION

    def test_string_alias_methodical(self):
        from modules.scripting.src.capabilities_narrative_pipeline import resolve_legacy_narrative_mode

        result = resolve_legacy_narrative_mode("methodical")
        assert result == SimulationMode.METHODICAL_CONSTRUCTION

    def test_string_alias_chaotic(self):
        from modules.scripting.src.capabilities_narrative_pipeline import resolve_legacy_narrative_mode

        result = resolve_legacy_narrative_mode("chaotic")
        assert result == SimulationMode.CHAOTIC_EXPLORATION

    def test_unknown_string_fallback(self):
        from modules.scripting.src.capabilities_narrative_pipeline import resolve_legacy_narrative_mode

        result = resolve_legacy_narrative_mode("unknown_mode")
        assert result == SimulationMode.METHODICAL_CONSTRUCTION

    def test_non_string_fallback(self):
        from modules.scripting.src.capabilities_narrative_pipeline import resolve_legacy_narrative_mode

        result = resolve_legacy_narrative_mode(123)
        assert result == SimulationMode.METHODICAL_CONSTRUCTION


class TestCreateNarrative:
    def test_basic_narrative(self, layers):
        from modules.scripting.src.capabilities_narrative_pipeline import create_narrative

        classifications = {
            str(layer.id): ClassificationResult(
                category="Test",
                reveal_style=RevealStyle.DRAG,
                reason="Test",
            )
            for layer in layers
        }
        narrative = create_narrative(layers, classifications)
        assert narrative.title is not None
        assert narrative.chapter_count >= 1

    def test_narrative_with_mode(self, layers):
        from modules.scripting.src.capabilities_narrative_pipeline import create_narrative

        classifications = {
            str(layer.id): ClassificationResult(
                category="Test",
                reveal_style=RevealStyle.DRAG,
                reason="Test",
            )
            for layer in layers
        }
        narrative = create_narrative(
            layers, classifications, simulation_mode=SimulationMode.LINEAR_TIMELAPSE
        )
        assert narrative.simulation_mode == SimulationMode.LINEAR_TIMELAPSE


class TestDeterminePerspective:
    def test_few_layers_business(self):
        from modules.scripting.src.capabilities_narrative_pipeline import _determine_perspective

        layers = [LayerEntity(id=LayerId(f"l{i}"), name=f"L{i}") for i in range(3)]
        classifications = {
            str(l.id): ClassificationResult(
                category="Test", reveal_style=RevealStyle.DRAG, reason="T"
            )
            for l in layers
        }
        result = _determine_perspective(layers, classifications)
        assert result == NarrativePerspective.BUSINESS

    def test_many_layers_technical(self):
        from modules.scripting.src.capabilities_narrative_pipeline import _determine_perspective

        layers = [LayerEntity(id=LayerId(f"l{i}"), name=f"L{i}") for i in range(25)]
        classifications = {}
        for i, l in enumerate(layers):
            style = [RevealStyle.DRAG, RevealStyle.BRUSH, RevealStyle.FADE, RevealStyle.NONE][i % 4]
            classifications[str(l.id)] = ClassificationResult(
                category="Test", reveal_style=style, reason="T"
            )
        result = _determine_perspective(layers, classifications)
        assert result == NarrativePerspective.TECHNICAL

    def test_medium_layers_creative(self):
        from modules.scripting.src.capabilities_narrative_pipeline import _determine_perspective

        layers = [LayerEntity(id=LayerId(f"l{i}"), name=f"L{i}") for i in range(10)]
        classifications = {
            str(l.id): ClassificationResult(
                category="Test", reveal_style=RevealStyle.DRAG, reason="T"
            )
            for l in layers
        }
        result = _determine_perspective(layers, classifications)
        assert result == NarrativePerspective.CREATIVE
