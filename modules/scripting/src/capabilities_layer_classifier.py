"""Layer classification capability for the active Scripting pipeline."""

from modules.scripting.src.contract_scripting_protocol import (
    ILayerClassifierProtocol,
)
from modules.scripting.src.taxonomy_scripting_constant import (
    DIAGONAL_ANGLE_TOLERANCE,
    HORIZONTAL_ASPECT_RATIO_THRESHOLD,
    VERTICAL_ASPECT_RATIO_THRESHOLD,
)
from modules.scripting.src.taxonomy_scripting_vo import (
    ClassificationResult,
    LayerVO,
    MotionAxis,
    RevealStyleVO,
    ZLayer,
)
from modules.shared.src.utility_common_layer_name import is_fx_layer


# ─── Block 1: Module Declaration ───
class CapabilitiesLayerClassifier(ILayerClassifierProtocol):
    """Classify one PSD layer to determine its animation type and direction (FR-SCRIPTING-002)."""

    # ─── Block 2: Module Contract ───
    @staticmethod
    def classify_layer(layer: LayerVO) -> ClassificationResult:
        """Return the deterministic animation contract for one PSD layer."""
        # FX layers are static regardless of z-order; checked before BOTTOM.
        if is_fx_layer(layer.display_name):
            return CapabilitiesLayerClassifier._fx_result()
        if layer.z_layer == ZLayer.BOTTOM:
            return CapabilitiesLayerClassifier._background_result()

        name = layer.display_name.lower()
        width = float(layer.bounds.width)
        height = float(layer.bounds.height)

        directional = CapabilitiesLayerClassifier._classify_directional_side(
            name, width, height
        )
        if directional is not None:
            return directional

        if width <= 0 or height <= 0:
            return CapabilitiesLayerClassifier._drag_result(name)

        aspect_ratio = width / height
        angle = float(layer.bounds.angle_degrees) % 180.0
        is_diagonal = CapabilitiesLayerClassifier._is_diagonal(angle)
        return CapabilitiesLayerClassifier._classify_by_proportion(
            name, aspect_ratio, angle, is_diagonal
        )

    @staticmethod
    def resolve_source_direction(
        layer: LayerVO,
        axis: MotionAxis | str,
        previous: str | None,
    ) -> str:
        """Choose a stable semantic source direction for one artwork layer.

        Falls back to a deterministic left/right or top/bottom alternation when
        the layer name carries no explicit direction cue.
        """
        name = layer.display_name.lower()
        if axis == "horizontal":
            return CapabilitiesLayerClassifier._resolve_horizontal_direction(
                name, previous
            )
        if axis == "vertical":
            return CapabilitiesLayerClassifier._resolve_vertical_direction(
                name, previous
            )
        return "bottom-right" if previous == "bottom-left" else "bottom-left"

    # ─── Block 3: Module Helpers ───
    @staticmethod
    def _fx_result() -> ClassificationResult:
        return ClassificationResult(
            category="FX",
            reveal_style=RevealStyleVO.NONE,
            reason="FX layer (always-on, no motion)",
            motion="",
            source_direction="",
        )

    @staticmethod
    def _background_result() -> ClassificationResult:
        return ClassificationResult(
            category="BACKGROUND",
            reveal_style=RevealStyleVO.NONE,
            reason="Background layer (lowest z-order)",
            motion="",
            source_direction="",
        )

    @staticmethod
    def _classify_directional_side(
        name: str, width: float, height: float
    ) -> ClassificationResult | None:
        is_right_side = "right" in name
        is_left_side = "left" in name
        if not (is_right_side or is_left_side):
            return None
        if height > width:
            return ClassificationResult(
                category=name,
                reveal_style=RevealStyleVO.BRUSH,
                reason="Vertical semantic side artwork",
                motion="vertical",
                source_direction="top",
            )
        direction = "right" if is_right_side else "left"
        return ClassificationResult(
            category=name,
            reveal_style=RevealStyleVO.BRUSH,
            reason="Horizontal semantic side artwork",
            motion="horizontal",
            source_direction=direction,
        )

    @staticmethod
    def _is_diagonal(angle: float) -> bool:
        distance_from_cardinal = min(abs(angle), abs(angle - 90.0), abs(angle - 180.0))
        return distance_from_cardinal >= (45.0 - DIAGONAL_ANGLE_TOLERANCE)

    @staticmethod
    def _classify_by_proportion(
        name: str, aspect_ratio: float, angle: float, is_diagonal: bool
    ) -> ClassificationResult:
        if aspect_ratio >= HORIZONTAL_ASPECT_RATIO_THRESHOLD:
            return CapabilitiesLayerClassifier._horizontal_result(
                name, angle, is_diagonal
            )
        if aspect_ratio <= VERTICAL_ASPECT_RATIO_THRESHOLD and not is_diagonal:
            return ClassificationResult(
                category=name,
                reveal_style=RevealStyleVO.BRUSH,
                reason="Vertical elongated artwork",
                motion="vertical",
                source_direction="top",
            )
        return CapabilitiesLayerClassifier._drag_result(name)

    @staticmethod
    def _horizontal_result(
        name: str, angle: float, is_diagonal: bool
    ) -> ClassificationResult:
        if not is_diagonal:
            return ClassificationResult(
                category=name,
                reveal_style=RevealStyleVO.BRUSH,
                reason="Horizontal elongated artwork",
                motion="horizontal",
                source_direction="left",
            )
        source = "bottom-left" if angle <= 90.0 else "bottom-right"
        return ClassificationResult(
            category=name,
            reveal_style=RevealStyleVO.BRUSH,
            reason="Diagonal elongated artwork",
            motion="diagonal",
            source_direction=source,
        )

    @staticmethod
    def _drag_result(name: str) -> ClassificationResult:
        return ClassificationResult(
            category=name,
            reveal_style=RevealStyleVO.DRAG,
            reason="Standard artwork element",
            motion="vertical",
            source_direction="bottom" if "center" in name else "top",
        )

    @staticmethod
    def _resolve_horizontal_direction(name: str, previous: str | None) -> str:
        if "right" in name:
            return "right"
        if "left" in name:
            return "left"
        return "right" if previous == "left" else "left"

    @staticmethod
    def _resolve_vertical_direction(name: str, previous: str | None) -> str:
        if "center" in name or "bottom" in name:
            return "bottom"
        if "top" in name:
            return "top"
        return "top" if previous == "bottom" else "bottom"


__all__ = ["CapabilitiesLayerClassifier"]
