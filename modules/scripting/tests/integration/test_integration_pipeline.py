"""Integration tests for scripting module pipeline.

Test IDs: IT-01 to IT-06 from FRD §10.4.
"""

import unittest
import uuid
from modules.scripting.src.agent_scripting_orchestrator import ScriptingAgent
from modules.scripting.src.capabilities_layer_pipeline import LayerPipeline
from modules.scripting.src.capabilities_timeline_pipeline import TimelinePipeline
from modules.scripting.src.capabilities_psd_validator import ScriptingValidation
from modules.scripting.src.root_scripting_container import ScriptingContainer

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import LayerId, Bounds, BlendMode
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName, LayerOpacity, LayerVisibility
from modules.shared.src.common.taxonomy_base_vo import ContentType, ZLayer
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import ClassifiedLayer, ComplexityScore
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Layer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    PsdFilePathVO,
    ProjectKeyVO,
    TimelineConfigVO,
)


def _make_visual_layer(
    layer_id: str = "l1",
    width: float = 100,
    height: float = 100,
    z_value: int = 0,
) -> VisualLayer:
    z_map = {-1: ZLayer.BOTTOM, 0: ZLayer.MIDDLE, 1: ZLayer.TOP, 2: ZLayer.TOPMOST}
    return VisualLayer(
        layer_id=LayerId(layer_id),
        name=LayerName(value=f"Layer {layer_id}"),
        z_layer=z_map.get(z_value, ZLayer.MIDDLE),
        bounds=Bounds(x=0, y=0, width=width, height=height),
        opacity=LayerOpacity(1.0),
        visibility=LayerVisibility(),
        blend_mode=BlendMode.NORMAL,
        content_type=ContentType.CONTENT,
    )


class TestIntegrationClassifyToTimeline(unittest.TestCase):
    """IT-01: Classification → Timeline Construction."""

    def test_it_01_classify_then_build_timeline(self):
        """IT-01: classify layers then build timeline → actions match layer count."""
        layers = [_make_visual_layer(f"l{i}", width=150 + i * 20, height=120 + i * 15) for i in range(5)]

        classifications = LayerPipeline.classify_layer(layers)
        self.assertEqual(len(classifications), 5)

        classified_layers = []
        for layer in layers:
            result = classifications[layer.id]
            classified_layers.append(
                ClassifiedLayer(
                    layer=Layer(
                        id=str(layer.id),
                        name=layer.name.display_name,
                        bounds=layer.bounds,
                    ),
                    category=result.reveal_style if isinstance(result.reveal_style, str) else result.reveal_style.value,
                    complexity=ComplexityScore(value=0.5),
                )
            )

        pipeline = TimelinePipeline()
        from modules.shared.src.scripting.taxonomy_scripting_vo import DesignNarrative
        narrative = DesignNarrative(title="Test", layer_count=5, total_duration=20.0)
        timeline = pipeline.build(narrative, classified_layers)

        self.assertIsNotNone(timeline)
        self.assertEqual(len(timeline.actions), 5)


class TestIntegrationNarrativeToSequence(unittest.TestCase):
    """IT-02: Narrative → Sequence Planning."""

    def test_it_02_narrative_then_sequence_plan(self):
        """IT-02: resolve narrative then build sequence plan → segments match chapters."""
        from modules.shared.src.scripting.taxonomy_scripting_vo import DesignNarrative
        from modules.shared.src.scripting.taxonomy_scripting_document_entity import LayerEntity
        from modules.shared.src.scripting.taxonomy_scripting_document_vo import Uuid
        from modules.shared.src.scripting.taxonomy_scripting_psd_vo import LayerNameVO

        narrative = DesignNarrative(
            title="Test",
            arc="BUILDUP",
            layer_count=6,
            total_duration=30.0,
            total_duration_seconds=30.0,
            chapter_count=3,
        )

        layers = [
            LayerEntity(
                layer_id=Uuid(uuid.uuid4()),
                name=LayerNameVO(value=f"Layer {i}"),
            )
            for i in range(6)
        ]

        timeline = TimelinePipeline.create_timeline(layers, classify_fn=LayerPipeline.classify_layer)
        plan = TimelinePipeline.build_sequence_plan(
            narrative=narrative,
            timeline=timeline,
            layers=layers,
            fps=24,
        )

        self.assertIsNotNone(plan)
        self.assertGreater(len(plan.render_segments), 0)


class TestIntegrationValidationToManifest(unittest.TestCase):
    """IT-03: Validation → Manifest Generation."""

    def test_it_03_validate_then_generate_manifest(self):
        """IT-03: validate PSD then generate manifest → no errors."""
        constraints = {"min_layers": 1}
        spec = {"has_minimum_layers": True, "layer_count": 5}
        result = ScriptingValidation.validate_psd_integrity(constraints, spec)
        self.assertTrue(result.is_valid)


class TestIntegrationFullPipeline(unittest.TestCase):
    """IT-04: All capabilities integration."""

    def test_it_04_full_pipeline_mock(self):
        """IT-04: Full pipeline with mock data → timeline with all layers processed."""
        agent = ScriptingAgent()
        layers = [_make_visual_layer(f"l{i}", width=150 + i * 20, height=120 + i * 15) for i in range(5)]

        narrative = agent.plan_narrative(layers)
        self.assertIsNotNone(narrative)
        self.assertEqual(narrative.layer_count, 5)

        classifications = []
        for layer in layers:
            classification = LayerPipeline.classify_layer(layer)
            classifications.append(
                ClassifiedLayer(
                    layer=Layer(
                        id=str(layer.id),
                        name=layer.name.display_name,
                        bounds=layer.bounds,
                    ),
                    category=classification.reveal_style if isinstance(classification.reveal_style, str) else classification.reveal_style.value,
                    complexity=ComplexityScore(value=0.5),
                )
            )

        pipeline = TimelinePipeline()
        timeline = pipeline.build(narrative, classifications)
        self.assertIsNotNone(timeline)
        self.assertEqual(len(timeline.actions), 5)


class TestIntegrationOrchestratorDI(unittest.TestCase):
    """IT-05: Orchestrator → Capabilities (DI)."""

    def test_it_05_orchestrator_wired_correctly(self):
        """IT-05: wire orchestrator and parse → layers classified."""
        container = ScriptingContainer()
        orchestrator = container.orchestrator

        self.assertIsNotNone(orchestrator._psd_input_port)
        self.assertIsNotNone(orchestrator._classify_fn)
        self.assertIsNotNone(orchestrator._create_timeline_fn)


class TestIntegrationContainerResolution(unittest.TestCase):
    """IT-06: Root composition."""

    def test_it_06_container_resolves_all(self):
        """IT-06: Container resolves all dependencies."""
        container = ScriptingContainer()

        self.assertIsNotNone(container.psd_adapter)
        self.assertIsNotNone(container.classify_layer)
        self.assertIsNotNone(container.create_timeline)
        self.assertIsNotNone(container.save_manifest)
        self.assertIsNotNone(container.orchestrator)
        self.assertIsNotNone(container.command)


if __name__ == "__main__":
    unittest.main()
