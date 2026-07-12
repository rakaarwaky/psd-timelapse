"""
Layer Pipeline Module

Responsibilities:
- PSD layer classification
- Layer analysis and orientation/path direction
- Hierarchy analysis
- PSD input validation
- Duration estimation
"""

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    BACKGROUND_COVERAGE_THRESHOLD,
    HORIZONTAL_ASPECT_RATIO_THRESHOLD,
    MAX_DURATION,
    MIN_DURATION,
    VERTICAL_ASPECT_RATIO_THRESHOLD,
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    LayerClassification,
    Orientation,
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
)
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import (
    ResultBox,
    Err,
    Ok,
)
from modules.shared.src.scripting.taxonomy_scripting_document_entity import (
    LayerEntity,
    DocumentEntity,
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.contract_layer_classifier_protocol import (
    LayerClassifierProtocol,
)
from modules.shared.src.scripting.contract_layer_analyzer_protocol import (
    LayerAnalyzerProtocol,
)
from modules.shared.src.scripting.contract_layer_pipeline_protocol import (
    LayerPipelineProtocol,
)
from modules.shared.src.common.taxonomy_common_vo import LayerCollectionVO

ActionType = RevealStyle


class LayerPipeline(
    LayerClassifierProtocol, LayerAnalyzerProtocol, LayerPipelineProtocol
):
    # --- Protocol implementation (Public) ---

    # [Public] Classifies all visual layers in the document and returns a LayerCollectionVO.
    def classify(self, document: DocumentEntity) -> LayerCollectionVO:
        layers = document.metadata.get("layers", [])
        classified_items = []
        for layer in layers:
            if isinstance(layer, VisualLayer):
                classification = LayerPipeline.classify_layer(layer)
                complexity_val = LayerPipeline.calculate_complexity(layer)
                complexity = ComplexityScore(
                    value=complexity_val,
                    metrics=ComplexityMetrics(bound_area=complexity_val),
                )
                classified_items.append(
                    ClassifiedLayer(
                        layer=layer,
                        category=classification.category,
                        complexity=complexity,
                    )
                )
        return LayerCollectionVO(items=tuple(classified_items))

    # [Public] Analyzes and returns the ComplexityScore of a single layer.
    def analyze(self, layer: VisualLayer, document: DocumentEntity) -> ComplexityScore:
        complexity_value = LayerPipeline.calculate_complexity(layer)
        return ComplexityScore(
            value=complexity_value,
            metrics=ComplexityMetrics(bound_area=complexity_value),
        )

    # --- Classifier (Public) ---

    @staticmethod
    # [Public] Classifies a VisualLayer into background, texture, or standard categories.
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

    # --- Analysis (Helper) ---

    @staticmethod
    # [Helper] Determines physical orientation (HORIZONTAL, VERTICAL, SQUARE) of a layer from its bounds.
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
    # [Helper] Calculates a complexity scalar (0.0 to 1.0) based on bounds area ratio relative to canvas.
    def calculate_complexity(layer: VisualLayer) -> float:
        canvas_area = VIDEO_WIDTH * VIDEO_HEIGHT
        layer_area = layer.bounds.width * layer.bounds.height
        return min(1.0, layer_area / canvas_area) if canvas_area > 0 else 0.0

    @staticmethod
    # [Helper] Performs physical and temporal analysis of a single layer.
    def analyze_layer(
        layer: LayerEntity, canvas_width: int, canvas_height: int
    ) -> LayerAnalysis:
        layer_area = layer.bounds.width * layer.bounds.height
        canvas_area = canvas_width * canvas_height
        area_ratio = layer_area / canvas_area if canvas_area > 0 else 0.0

        return LayerAnalysis(
            layer_id=layer.id,
            orientation=LayerPipeline.get_orientation(layer),
            duration=LayerPipeline.calculate_duration(
                layer, canvas_width, canvas_height
            ),
            area_ratio=round(area_ratio, 4),
        )

    # --- Hierarchy ---

    @staticmethod
    # [Helper] Analyzes root/child structure and hierarchy depth of layers.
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
    # [Helper] Calculates the maximum depth of the nested parent-child tree.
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
    # [Helper] Calculates the precise animation duration for a single layer based on size.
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

    # --- Batch helpers ---

    @staticmethod
    # [Helper] Classifies all layers in a sequence, returning ID-to-classification mapping.
    def classify_all_layers(
        layers: list[LayerEntity],
    ) -> dict[str, LayerClassification]:
        return {layer.id: LayerPipeline.classify_layer(layer) for layer in layers}

    @staticmethod
    # [Helper] Analyzes physical properties of a sequence of layers.
    def analyze_layers(
        layers: list[LayerEntity], canvas_width: int, canvas_height: int
    ) -> list[LayerAnalysis]:
        return [
            LayerPipeline.analyze_layer(layer, canvas_width, canvas_height)
            for layer in layers
        ]
