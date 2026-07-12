"""
Layer Pipeline Module

Responsibilities:
- PSD layer classification
- Layer analysis and orientation/path direction
- Hierarchy analysis
- PSD input validation
- Duration estimation
"""

from typing import List

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    BACKGROUND_COVERAGE_THRESHOLD,
    BRUSH_DURATION,
    DRAG_DURATION,
    FADE_DURATION,
    HORIZONTAL_ASPECT_RATIO_THRESHOLD,
    HOLD_DURATION,
    INTRO_DURATION,
    MAX_DURATION,
    MIN_DURATION,
    OUTRO_DURATION,
    VERTICAL_ASPECT_RATIO_THRESHOLD,
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    LayerClassification,
    Orientation,
    PathDirection,
)
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import (
    ClassificationResult,
    LayerAnalysis,
    HierarchyResult,
    ComplexityScore,
    ClassifiedLayer,
    ComplexityMetrics,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    RevealStyle,
    SequencingStrategy,
    ResultBox,
    Err,
    Ok,
)
from modules.shared.src.scripting.taxonomy_scripting_document_entity import (
    LayerEntity,
    DocumentEntity,
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.contract_layer_classifier_protocol import LayerClassifierProtocol
from modules.shared.src.scripting.contract_layer_analyzer_protocol import LayerAnalyzerProtocol
from modules.shared.src.scripting.contract_layer_pipeline_protocol import LayerPipelineProtocol
from modules.shared.src.common.taxonomy_common_vo import LayerCollectionVO

ActionType = RevealStyle


class LayerPipeline(LayerClassifierProtocol, LayerAnalyzerProtocol, LayerPipelineProtocol):
    # --- Classifier ---

    @staticmethod
    def classify_layer(layer: VisualLayer) -> ClassificationResult:
        canvas_area = VIDEO_WIDTH * VIDEO_HEIGHT
        layer_area = layer.bounds.width * layer.bounds.height
        layer_coverage = layer_area / canvas_area if canvas_area > 0 else 0

        if layer.z_layer.value == 0 and layer_coverage > BACKGROUND_COVERAGE_THRESHOLD:
            return ClassificationResult(
                category="BACKGROUND",
                reveal_style=ActionType.NONE,
                reason="Background layer (z=0, >80% coverage)",
            )

        if layer.bounds.width > 0 and layer.bounds.height > 0:
            aspect_ratio = layer.bounds.width / layer.bounds.height

            if aspect_ratio > HORIZONTAL_ASPECT_RATIO_THRESHOLD:
                return ClassificationResult(
                    category=layer.name.display_name,
                    reveal_style=ActionType.BRUSH,
                    reason=f"Horizontal texture (aspect {aspect_ratio:.1f}:1)",
                )
            if aspect_ratio < VERTICAL_ASPECT_RATIO_THRESHOLD:
                return ClassificationResult(
                    category=layer.name.display_name,
                    reveal_style=ActionType.BRUSH,
                    reason=f"Vertical texture (aspect 1:{1 / aspect_ratio:.1f})",
                )

        return ClassificationResult(
            category=layer.name.display_name,
            reveal_style=ActionType.DRAG,
            reason="Standard element",
            direction="top",
        )

    # --- Analysis ---

    @staticmethod
    def get_orientation(layer: LayerEntity) -> Orientation:
        width = layer.bounds.width
        height = layer.bounds.height

        if width > height:
            return Orientation.HORIZONTAL
        elif height > width:
            return Orientation.VERTICAL
        else:
            return Orientation.SQUARE

    @staticmethod
    def get_path_direction(
        orientation: Orientation, action_type: ActionType
    ) -> PathDirection:
        is_horizontal = orientation in (Orientation.HORIZONTAL, Orientation.SQUARE)

        if action_type == ActionType.DRAG:
            return PathDirection.VERTICAL if is_horizontal else PathDirection.HORIZONTAL
        else:
            return PathDirection.HORIZONTAL if is_horizontal else PathDirection.VERTICAL

    @staticmethod
    def sort_layers_by_z_index(layers: list[LayerEntity]) -> list[LayerEntity]:
        return sorted(layers, key=lambda layer: layer.z_index.value)

    @staticmethod
    def validate_psd_layers(layers: List[VisualLayer]) -> List[VisualLayer]:
        return [layer for layer in layers if layer is not None]

    @staticmethod
    def calculate_complexity(layer: VisualLayer) -> float:
        canvas_area = VIDEO_WIDTH * VIDEO_HEIGHT
        layer_area = layer.bounds.width * layer.bounds.height
        return min(1.0, layer_area / canvas_area) if canvas_area > 0 else 0.0

    @staticmethod
    def analyze_layer(
        layer: LayerEntity, canvas_width: int, canvas_height: int
    ) -> LayerAnalysis:
        layer_area = layer.bounds.width * layer.bounds.height
        canvas_area = canvas_width * canvas_height
        area_ratio = layer_area / canvas_area if canvas_area > 0 else 0.0

        return LayerAnalysis(
            layer_id=layer.id,
            orientation=LayerPipeline.get_orientation(layer),
            duration=LayerPipeline.calculate_duration(layer, canvas_width, canvas_height),
            area_ratio=round(area_ratio, 4),
        )

    # --- Hierarchy ---

    @staticmethod
    def analyze_layer_hierarchy(layers: list[dict]) -> ResultBox:
        if not layers:
            return Err("No layers found in document")

        root_layers = [layer for layer in layers if layer.get("parent_id") is None]
        child_layers = [layer for layer in layers if layer.get("parent_id") is not None]

        return Ok(
            HierarchyResult(
                total_layers=len(layers),
                root_layers=len(root_layers),
                child_layers=len(child_layers),
                max_depth=LayerPipeline._calculate_max_depth(layers),
            )
        )

    @staticmethod
    def _calculate_max_depth(layers: list[dict]) -> int:
        if not layers:
            return 0
        parents = {layer.get("id"): layer.get("parent_id") for layer in layers}
        max_depth = 0
        for layer_id in parents:
            depth = 0
            current = layer_id
            while parents.get(current) is not None:
                depth += 1
                current = parents[current]
            max_depth = max(max_depth, depth)
        return max_depth + 1

    # --- Duration ---

    @staticmethod
    def get_duration_for_action(action_type: ActionType) -> float:
        if action_type == ActionType.DRAG:
            return DRAG_DURATION
        elif action_type == ActionType.BRUSH:
            return BRUSH_DURATION
        return FADE_DURATION

    @staticmethod
    def calculate_duration(
        layer: LayerEntity, canvas_width: int, canvas_height: int
    ) -> float:
        layer_area = layer.bounds.width * layer.bounds.height
        canvas_area = canvas_width * canvas_height

        if canvas_area == 0:
            return MIN_DURATION

        ratio = min(1.0, layer_area / canvas_area)
        duration = MIN_DURATION + (ratio * (MAX_DURATION - MIN_DURATION))

        return round(duration, 2)

    @staticmethod
    def estimate_duration(layer_count: int, strategy: SequencingStrategy) -> float:
        avg_duration = (DRAG_DURATION + BRUSH_DURATION) / 2

        if strategy == SequencingStrategy.PARALLEL:
            return INTRO_DURATION + avg_duration + OUTRO_DURATION
        else:
            return (
                INTRO_DURATION
                + layer_count * (avg_duration + HOLD_DURATION)
                + OUTRO_DURATION
            )

    @staticmethod
    def calculate_start_time(
        strategy: SequencingStrategy, current_time: float, intro_duration: float
    ) -> float:
        if strategy == SequencingStrategy.PARALLEL:
            return intro_duration
        return current_time

    # --- Batch helpers ---

    @staticmethod
    def get_alternating_action_type(index: int) -> RevealStyle:
        if index % 2 == 0:
            return ActionType.BRUSH
        return ActionType.DRAG

    @staticmethod
    def classify_all_layers(layers: list[LayerEntity]) -> dict[str, LayerClassification]:
        return {layer.id: LayerPipeline.classify_layer(layer) for layer in layers}

    @staticmethod
    def analyze_layers(
        layers: list[LayerEntity], canvas_width: int, canvas_height: int
    ) -> list[LayerAnalysis]:
        return [LayerPipeline.analyze_layer(layer, canvas_width, canvas_height) for layer in layers]

    # --- Protocol implementation ---

    def classify(self, document: DocumentEntity) -> LayerCollectionVO:
        layers = document.metadata.get("layers", [])
        classified_items = []
        for layer in layers:
            if isinstance(layer, VisualLayer):
                classification = LayerPipeline.classify_layer(layer)
                complexity_val = LayerPipeline.calculate_complexity(layer)
                complexity = ComplexityScore(
                    value=complexity_val,
                    metrics=ComplexityMetrics(bound_area=complexity_val)
                )
                classified_items.append(
                    ClassifiedLayer(
                        layer=layer,
                        category=classification.category,
                        complexity=complexity,
                    )
                )
        return LayerCollectionVO(items=tuple(classified_items))

    def analyze(self, layer: VisualLayer, document: DocumentEntity) -> ComplexityScore:
        complexity_value = LayerPipeline.calculate_complexity(layer)
        return ComplexityScore(
            value=complexity_value,
            metrics=ComplexityMetrics(bound_area=complexity_value)
        )
