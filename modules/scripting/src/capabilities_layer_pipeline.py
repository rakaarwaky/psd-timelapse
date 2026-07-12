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
    Orientation,
)
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import (
    ClassificationResult,
    LayerAnalysis,
    HierarchyResult,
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
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.contract_layer_pipeline_protocol import (
    LayerPipelineProtocol,
)
from modules.shared.src.common.taxonomy_common_vo import ScalarVO
from modules.shared.src.common.taxonomy_base_vo import ZLayer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    CanvasWidthVO,
    CanvasHeightVO,
)

ActionType = RevealStyle


class LayerPipeline(LayerPipelineProtocol):
    # --- Public methods (core workflow) ---

    # [Public] Classifies a single layer OR batch of layers.
    # Input: VisualLayer (single) OR list[VisualLayer] (batch)
    # Output: ClassificationResult (single) OR dict[str, ClassificationResult] (batch)
    @staticmethod
    def classify_layer(
        layer_or_layers,
        canvas_width: int = 0,
        canvas_height: int = 0,
    ):
        # Single layer
        if isinstance(layer_or_layers, VisualLayer):
            layer = layer_or_layers
            if canvas_width > 0 and canvas_height > 0:
                canvas_area = canvas_width * canvas_height
            else:
                canvas_area = VIDEO_WIDTH * VIDEO_HEIGHT
            layer_area = layer.bounds.width * layer.bounds.height
            layer_coverage = layer_area / canvas_area if canvas_area > 0 else 0

            if layer.z_layer == ZLayer.BOTTOM and layer_coverage > BACKGROUND_COVERAGE_THRESHOLD:
                return ClassificationResult(
                    category="BACKGROUND",
                    reveal_style=ActionType.NONE,
                    reason="Background layer (bottom layer, >80% coverage)",
                    motion="vertical",
                )

            motion = "vertical"
            if layer.bounds.width > 0 and layer.bounds.height > 0:
                aspect_ratio = layer.bounds.width / layer.bounds.height

                if aspect_ratio > HORIZONTAL_ASPECT_RATIO_THRESHOLD:
                    return ClassificationResult(
                        category=layer.name.display_name,
                        reveal_style=ActionType.BRUSH,
                        reason=f"Horizontal texture (aspect {aspect_ratio:.1f}:1)",
                        motion="horizontal",
                    )
                if aspect_ratio < VERTICAL_ASPECT_RATIO_THRESHOLD:
                    return ClassificationResult(
                        category=layer.name.display_name,
                        reveal_style=ActionType.BRUSH,
                        reason=f"Vertical texture (aspect 1:{1 / aspect_ratio:.1f})",
                        motion="vertical",
                    )

            return ClassificationResult(
                category=layer.name.display_name,
                reveal_style=ActionType.DRAG,
                reason="Standard element",
                direction="top",
                motion=motion,
            )

        # Batch layers
        elif isinstance(layer_or_layers, list):
            valid_layers = [lyr for lyr in layer_or_layers if isinstance(lyr, (VisualLayer, LayerEntity))]
            print(f"DEBUG: valid_layers count = {len(valid_layers)}")
            calculated_width = max((lyr.bounds.x + lyr.bounds.width for lyr in valid_layers), default=0)
            calculated_height = max((lyr.bounds.y + lyr.bounds.height for lyr in valid_layers), default=0)
            w = max(calculated_width, VIDEO_WIDTH)
            h = max(calculated_height, VIDEO_HEIGHT)
            return {
                layer.id: LayerPipeline.classify_layer(layer, canvas_width=w, canvas_height=h)
                for layer in valid_layers
            }

    # [Public] Analyzes a single layer OR batch of layers.
    # Input: LayerEntity (single) OR list[LayerEntity] (batch)
    # Output: LayerAnalysis (single) OR list[LayerAnalysis] (batch)
    @staticmethod
    def analyze_layer(layer_or_layers, canvas_width: int = 0, canvas_height: int = 0):
        # Single layer
        if isinstance(layer_or_layers, (VisualLayer, LayerEntity)):
            layer = layer_or_layers
            layer_area = layer.bounds.width * layer.bounds.height
            canvas_area = canvas_width * canvas_height
            area_ratio = layer_area / canvas_area if canvas_area > 0 else 0.0

            return LayerAnalysis(
                layer_id=layer.id,
                orientation=LayerPipeline.get_orientation(layer),
                duration=LayerPipeline.calculate_duration(
                    layer, CanvasWidthVO(value=canvas_width), CanvasHeightVO(value=canvas_height)
                ),
                area_ratio=round(area_ratio, 4),
                complexity=LayerPipeline.calculate_complexity(layer).value,
            )

        # Batch layers
        elif isinstance(layer_or_layers, list):
            return [
                LayerPipeline.analyze_layer(layer, canvas_width, canvas_height)
                for layer in layer_or_layers
            ]

    # [Public] Analyzes hierarchy structure of layers.
    # Input: list[dict] (layers with parent_id info)
    # Output: ResultBox with HierarchyResult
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

    # --- Helper methods (support public methods) ---

    # [Helper] Determines physical orientation (HORIZONTAL, VERTICAL, SQUARE) of a layer from its bounds.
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

    # [Helper] Calculates a complexity scalar (0.0 to 1.0) based on bounds area ratio relative to canvas.
    @staticmethod
    def calculate_complexity(layer: VisualLayer) -> ScalarVO:
        canvas_area = VIDEO_WIDTH * VIDEO_HEIGHT
        layer_area = layer.bounds.width * layer.bounds.height
        value = min(1.0, layer_area / canvas_area) if canvas_area > 0 else 0.0
        return ScalarVO(value=value)

    # [Helper] Calculates the precise animation duration for a single layer based on size.
    @staticmethod
    def calculate_duration(
        layer: LayerEntity, canvas_width: CanvasWidthVO, canvas_height: CanvasHeightVO
    ) -> float:
        layer_area = layer.bounds.width * layer.bounds.height
        canvas_area = canvas_width.value * canvas_height.value

        if canvas_area == 0:
            return MIN_DURATION

        ratio = min(1.0, layer_area / canvas_area)
        duration = MIN_DURATION + (ratio * (MAX_DURATION - MIN_DURATION))

        return round(duration, 2)

    # [Helper] Calculates the maximum depth of the nested parent-child tree.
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
