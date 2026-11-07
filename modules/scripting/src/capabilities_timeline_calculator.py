"""Duration calculation capability for the active Scripting pipeline."""

from modules.shared.src.common.taxonomy_common_vo import Duration
from modules.shared.src.scripting.contract_timeline_calculator_protocol import (
    ITimelineCalculatorProtocol,
)
from modules.shared.src.scripting.taxonomy_scripting_constant import (
    BRUSH_DURATION,
    CLIP_MASK_DURATION_SECONDS,
    DRAG_DURATION,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import RevealStyleVO


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesTimelineCalculator(ITimelineCalculatorProtocol):
    """Calculate the sequential duration for a layer based on its animation style (FR-SCRIPTING-003)."""

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    @staticmethod
    def calculate_duration(reveal_style: RevealStyleVO) -> Duration:
        """Return the product duration for the layer's supported animation mode."""
        if reveal_style == RevealStyleVO.NONE:
            return Duration(seconds=0.0)
        if reveal_style == RevealStyleVO.BRUSH:
            return Duration(seconds=BRUSH_DURATION)
        return Duration(seconds=DRAG_DURATION)

    @staticmethod
    def calculate_clip_duration(reveal_style: RevealStyleVO) -> Duration:
        """Return the post-reveal silhouette clip duration for animated layers."""
        if reveal_style in {RevealStyleVO.BRUSH, RevealStyleVO.DRAG}:
            return Duration(seconds=CLIP_MASK_DURATION_SECONDS)
        return Duration(seconds=0.0)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return "CapabilitiesTimelineCalculator()"


__all__ = ["CapabilitiesTimelineCalculator"]
