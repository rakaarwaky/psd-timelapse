"""Layer classification capability for the active Scripting pipeline."""

from modules.shared.src.common.taxonomy_base_vo import ZLayer
from modules.shared.src.common.taxonomy_layer_vo import LayerVO
from modules.shared.src.scripting.contract_layer_classifier_protocol import (
    LayerClassifierProtocol,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    DIAGONAL_ANGLE_TOLERANCE,
    HORIZONTAL_ASPECT_RATIO_THRESHOLD,
    VERTICAL_ASPECT_RATIO_THRESHOLD,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    ClassificationResult,
    RevealStyleVO,
)


class LayerClassifier(LayerClassifierProtocol):
    """Classify one PSD layer to determine its animation type and direction (FR-002)."""

    @staticmethod
    def classify_layer(layer: LayerVO) -> ClassificationResult:
        """Return the deterministic animation contract for one layer."""
        if layer.z_layer == ZLayer.BOTTOM:
            return ClassificationResult(
                category="BACKGROUND",
                reveal_style=RevealStyleVO.NONE,
                reason="Background layer (lowest z-order)",
                motion="",
                source_direction="",
            )

        name = layer.display_name.lower()
        is_right_side = "right" in name
        is_left_side = "left" in name
        width = float(layer.bounds.width)
        height = float(layer.bounds.height)
        if is_right_side or is_left_side:
            if height > width:
                return ClassificationResult(
                    category=layer.display_name,
                    reveal_style=RevealStyleVO.BRUSH,
                    reason="Vertical semantic side artwork",
                    motion="vertical",
                    source_direction="top",
                )
            direction = "right" if is_right_side else "left"
            return ClassificationResult(
                category=layer.display_name,
                reveal_style=RevealStyleVO.BRUSH,
                reason="Horizontal semantic side artwork",
                motion="horizontal",
                source_direction=direction,
            )

        if width > 0 and height > 0:
            aspect_ratio = width / height
            angle = float(layer.bounds.angle_degrees) % 180.0
            distance_from_cardinal = min(
                abs(angle), abs(angle - 90.0), abs(angle - 180.0)
            )
            is_diagonal = distance_from_cardinal >= (45.0 - DIAGONAL_ANGLE_TOLERANCE)

            if aspect_ratio >= HORIZONTAL_ASPECT_RATIO_THRESHOLD:
                if is_diagonal:
                    source = "bottom-left" if angle <= 90.0 else "bottom-right"
                    return ClassificationResult(
                        category=layer.display_name,
                        reveal_style=RevealStyleVO.BRUSH,
                        reason="Diagonal elongated artwork",
                        motion="diagonal",
                        source_direction=source,
                    )
                return ClassificationResult(
                    category=layer.display_name,
                    reveal_style=RevealStyleVO.BRUSH,
                    reason="Horizontal elongated artwork",
                    motion="horizontal",
                    source_direction="left",
                )

            if aspect_ratio <= VERTICAL_ASPECT_RATIO_THRESHOLD and not is_diagonal:
                return ClassificationResult(
                    category=layer.display_name,
                    reveal_style=RevealStyleVO.BRUSH,
                    reason="Vertical elongated artwork",
                    motion="vertical",
                    source_direction="top",
                )

        return ClassificationResult(
            category=layer.display_name,
            reveal_style=RevealStyleVO.DRAG,
            reason="Standard artwork element",
            motion="vertical",
            source_direction="bottom" if "center" in name else "top",
        )

    @staticmethod
    def resolve_source_direction(
        layer: LayerVO, axis: str, previous: str | None
    ) -> str:
        """Choose a stable semantic source direction for one artwork layer.

        Falls back to a deterministic left/right or top/bottom alternation when
        the layer name carries no explicit direction cue.
        """
        name = layer.display_name.lower()
        if axis == "horizontal":
            if "right" in name:
                return "right"
            if "left" in name:
                return "left"
            return "right" if previous == "left" else "left"
        if axis == "vertical":
            if "center" in name or "bottom" in name:
                return "bottom"
            if "top" in name:
                return "top"
            return "top" if previous == "bottom" else "bottom"
        if previous == "bottom-left":
            return "bottom-right"
        return "bottom-left"
