"""
Purpose: PSD layer classification, analysis, orientation detection, hierarchy analysis, and duration estimation.
"""

from collections.abc import MutableMapping, Sequence
from typing import Callable

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    HORIZONTAL_ASPECT_RATIO_THRESHOLD,
    MAX_DURATION,
    MIN_DURATION,
    VERTICAL_ASPECT_RATIO_THRESHOLD,
    DIAGONAL_ANGLE_TOLERANCE,
    VIDEO_WIDTH,
    VIDEO_HEIGHT,
    AXIS_POOL,
    OPPOSITE,
)
from modules.shared.src.scripting.taxonomy_scripting_narrative_vo import (
    Orientation,
)
from modules.shared.src.scripting.taxonomy_scripting_analysis_vo import (
    ClassificationResult,
    LayerAnalysis,
    HierarchyResult,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import RevealStyleVO
from modules.shared.src.scripting.taxonomy_scripting_validation_vo import (
    ResultBox,
    Err,
    Ok,
)
from modules.shared.src.scripting.taxonomy_scripting_document_entity import (
    LayerEntity,
)
from modules.shared.src.scripting.taxonomy_scripting_document_vo import Uuid
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.contract_layer_pipeline_protocol import (
    LayerPipelineProtocol,
)
from modules.shared.src.common.taxonomy_common_vo import CountVO, LayerId, ScalarVO
from modules.shared.src.common.taxonomy_base_vo import ZLayer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    CanvasWidthVO,
    CanvasHeightVO,
)

ActionType = RevealStyleVO

_ClfFn = Callable[[VisualLayer | LayerEntity], ClassificationResult]


class LayerPipeline(LayerPipelineProtocol):
    # --- Private helpers ---

    @staticmethod
    def _diagonal_source(angle_deg: float) -> str:
        """Map an oriented major-axis angle to a diagonal source corner.

        angle near 45° -> bottom-left (object rises to the right)
        angle near 135° -> bottom-right (object rises to the left)
        """
        a = angle_deg % 180.0
        return "bottom-left" if abs(a - 45.0) <= abs(a - 135.0) else "bottom-right"

    @staticmethod
    def axis_key(motion: str) -> tuple:
        """Group key for alternation: diagonals all share one pool."""
        if motion == "diagonal":
            return ("diagonal",)
        return (motion,)

    @staticmethod
    def random_source(motion: str) -> str:
        """Initial (first animated layer) source direction, random per axis."""
        import secrets
        pool = AXIS_POOL.get(motion, ("top", "bottom"))
        return secrets.choice(pool)

    @staticmethod
    def motion_from_source(source: str) -> str:
        """DRAG travels along the axis of its entry edge."""
        if source in ("top", "bottom"):
            return "vertical"
        if source in ("left", "right"):
            return "horizontal"
        return "diagonal"

    @staticmethod
    def resolve_source_direction(
        motion: str,
        last_source: dict,
    ) -> tuple[str, str]:
        """Resolve source direction with alternation logic.

        Returns (motion, source_direction).
        """
        axis = LayerPipeline.axis_key(motion)
        prev = last_source.get(axis)
        source = LayerPipeline.random_source(motion) if prev is None else OPPOSITE[prev]
        last_source[axis] = source
        return motion, source

    @staticmethod
    def adjust_motion_for_reveal(
        reveal_style: object,
        source: str,
        current_motion: str,
    ) -> str:
        """Adjust motion based on reveal style. DRAG follows entry axis."""
        reveal_val = getattr(reveal_style, "value", reveal_style)
        if reveal_val == "drag":
            return LayerPipeline.motion_from_source(source)
        return current_motion

    @staticmethod
    def classify_layers_batch(
        layers: list,
        classify_fn: _ClfFn,
    ) -> list:
        """Classify a batch of layers with sorting and alternation logic.

        Handles bottom->top ordering, background detection, source direction
        alternation, and reveal-style motion adjustment.
        """
        from modules.shared.src.scripting.taxonomy_scripting_psd_vo import LayerClassificationVO

        results = []
        ordered = sorted(layers, key=lambda lyr: lyr.z_layer.value)
        last_source: dict = {}

        for layer in ordered:
            if classify_fn is None:
                break
            classification = classify_fn(layer)
            if getattr(layer, "z_layer", None) == ZLayer.BOTTOM:
                results.append(
                    LayerClassificationVO(
                        category=classification.category,
                        reveal_style=classification.reveal_style,
                        reason=classification.reason,
                        motion="",
                        source_direction="",
                    )
                )
                continue

            motion = getattr(classification, "motion", "") or "vertical"
            motion, source = LayerPipeline.resolve_source_direction(motion, last_source)
            motion = LayerPipeline.adjust_motion_for_reveal(
                classification.reveal_style, source, motion
            )

            results.append(
                LayerClassificationVO(
                    category=classification.category,
                    reveal_style=classification.reveal_style,
                    reason=classification.reason,
                    motion=motion,
                    source_direction=source,
                )
            )
        return results

    # --- Public methods (core workflow) ---

    # [Public] Classifies a single layer OR batch of layers.
    @staticmethod
    def classify_layer(
        layer_or_layers: VisualLayer | LayerEntity | Sequence[VisualLayer | LayerEntity],
        canvas_width: int = 0,
        canvas_height: int = 0,
    ) -> ClassificationResult | dict[LayerId | Uuid, ClassificationResult] | None:
        # Single layer
        if isinstance(layer_or_layers, VisualLayer):
            layer = layer_or_layers

            # Background = visually lowest layer (z=BOTTOM). Determined by
            # z-order alone: simpler and faster than coverage computation, and
            # robust to transparent padding in the layer bbox.
            if layer.z_layer == ZLayer.BOTTOM:
                return ClassificationResult(
                    category="BACKGROUND",
                    reveal_style=ActionType.NONE,
                    reason="Background layer (lowest z-order)",
                    motion="vertical",
                    source_direction="top",
                )

            motion = ""
            source_direction = "top"
            if layer.bounds.width > 0 and layer.bounds.height > 0:
                aspect_ratio = layer.bounds.width / layer.bounds.height
                angle = layer.bounds.angle_degrees % 180.0
                # Distance of the major axis from the nearest cardinal axis
                # (0/180 = horizontal, 90 = vertical). Near 45/135 (dist ~45)
                # => diagonal => BRUSH along the diagonal.
                dist_from_cardinal = min(abs(angle - 0), abs(angle - 90), abs(angle - 180))
                is_diagonal = dist_from_cardinal >= (45.0 - DIAGONAL_ANGLE_TOLERANCE)

                # Diagonal elongated layers -> BRUSH along the diagonal so the
                # reveal follows the object's true elongation axis.
                if aspect_ratio >= HORIZONTAL_ASPECT_RATIO_THRESHOLD and is_diagonal:
                    return ClassificationResult(
                        category=layer.name.display_name,
                        reveal_style=ActionType.BRUSH,
                        reason=f"Diagonal texture (aspect {aspect_ratio:.1f}:1, angle {angle:.0f}°)",
                        motion="diagonal",
                        source_direction=LayerPipeline._diagonal_source(angle),
                    )
                if aspect_ratio >= HORIZONTAL_ASPECT_RATIO_THRESHOLD and not is_diagonal:
                    return ClassificationResult(
                        category=layer.name.display_name,
                        reveal_style=ActionType.BRUSH,
                        reason=f"Horizontal texture (aspect {aspect_ratio:.1f}:1, angle {angle:.0f}°)",
                        motion="horizontal",
                        source_direction="left",
                    )
                if aspect_ratio <= VERTICAL_ASPECT_RATIO_THRESHOLD and not is_diagonal:
                    return ClassificationResult(
                        category=layer.name.display_name,
                        reveal_style=ActionType.BRUSH,
                        reason=f"Vertical texture (aspect 1:{1 / aspect_ratio:.1f}, angle {angle:.0f}°)",
                        motion="vertical",
                        source_direction="top",
                    )

            return ClassificationResult(
                category=layer.name.display_name,
                reveal_style=ActionType.DRAG,
                reason="Standard element",
                motion=motion or "vertical",
                source_direction=source_direction or "top",
            )

        # Batch layers
        elif isinstance(layer_or_layers, list):
            valid_layers = [lyr for lyr in layer_or_layers if isinstance(lyr, (VisualLayer, LayerEntity))]
            print(f"DEBUG: valid_layers count = {len(valid_layers)}")
            return {
                layer.id: LayerPipeline._classify_single(layer)
                for layer in valid_layers
            }
        return None

    # [Public] Analyzes a single layer OR batch of layers.
    @staticmethod
    def analyze_layer(
        layer_or_layers: VisualLayer | LayerEntity | Sequence[VisualLayer | LayerEntity],
        canvas_width: int = 0,
        canvas_height: int = 0,
    ) -> LayerAnalysis | list[LayerAnalysis] | None:
        # Single layer
        if isinstance(layer_or_layers, (VisualLayer, LayerEntity)):
            layer = layer_or_layers
            layer_area = layer.bounds.width * layer.bounds.height
            canvas_area = canvas_width * canvas_height
            area_ratio = layer_area / canvas_area if canvas_area > 0 else 0.0

            return LayerAnalysis(
                layer_id=str(layer.id),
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
                LayerPipeline._analyze_single(layer, canvas_width, canvas_height)
                for layer in layer_or_layers
            ]
        return None

    @staticmethod
    def _classify_single(layer: VisualLayer | LayerEntity) -> ClassificationResult:
        result = LayerPipeline.classify_layer(layer)
        if not isinstance(result, ClassificationResult):
            raise TypeError("single-layer classification returned a batch result")
        return result

    @staticmethod
    def _analyze_single(
        layer: VisualLayer | LayerEntity,
        canvas_width: int,
        canvas_height: int,
    ) -> LayerAnalysis:
        result = LayerPipeline.analyze_layer(layer, canvas_width, canvas_height)
        if not isinstance(result, LayerAnalysis):
            raise TypeError("single-layer analysis returned a batch result")
        return result

    # [Public] Analyzes hierarchy structure of layers.
    @staticmethod
    def analyze_layer_hierarchy(
        layers: Sequence[MutableMapping[str, object]],
    ) -> ResultBox:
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
    def get_orientation(layer: VisualLayer | LayerEntity) -> Orientation:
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
    def calculate_complexity(layer: VisualLayer | LayerEntity) -> ScalarVO:
        canvas_area = VIDEO_WIDTH * VIDEO_HEIGHT
        layer_area = layer.bounds.width * layer.bounds.height
        value = min(1.0, layer_area / canvas_area) if canvas_area > 0 else 0.0
        return ScalarVO(value=value)

    # [Helper] Calculates the precise animation duration for a single layer based on size.
    @staticmethod
    def calculate_duration(
        layer: VisualLayer | LayerEntity,
        canvas_width: CanvasWidthVO | int,
        canvas_height: CanvasHeightVO | int,
    ) -> float:
        layer_area = layer.bounds.width * layer.bounds.height
        width = canvas_width.value if isinstance(canvas_width, CanvasWidthVO) else canvas_width
        height = canvas_height.value if isinstance(canvas_height, CanvasHeightVO) else canvas_height
        canvas_area = width * height

        if canvas_area == 0:
            return MIN_DURATION

        ratio = min(1.0, layer_area / canvas_area)
        duration = MIN_DURATION + (ratio * (MAX_DURATION - MIN_DURATION))

        return round(duration, 2)

    # [Helper] Calculates the maximum depth of the nested parent-child tree.
    @staticmethod
    def _calculate_max_depth(
        layers: Sequence[MutableMapping[str, object]],
    ) -> CountVO:
        if not layers:
            return CountVO(value=0)
        parents = {layer.get("id"): layer.get("parent_id") for layer in layers}
        max_depth = 0
        for layer_id in parents:
            depth = 0
            current = layer_id
            while parents.get(current) is not None:
                depth += 1
                current = parents[current]
            max_depth = max(max_depth, depth)
        return CountVO(value=max_depth + 1)
