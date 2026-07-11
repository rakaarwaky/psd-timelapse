# PURPOSE: Animator domain enumerations (taxonomy layer).

from enum import StrEnum


class ActionType(StrEnum):
    GENERIC = "generic"
    MOTION = "motion"
    REVEAL = "reveal"
    TRANSFORM = "transform"
    PAINT = "paint"


class ActionCategory(StrEnum):
    MOTION = "motion"
    REVEAL = "reveal"
    TRANSFORM = "transform"
    PAINT = "paint"
    EFFECT = "effect"
    STRUCTURAL = "structural"
    DRAG = "drag"


class Alignment(StrEnum):
    CENTER = "center"
    LEFT = "left"
    RIGHT = "right"
    TOP = "top"
    BOTTOM = "bottom"


class BrushPathType(StrEnum):
    CURVED = "curved"
    STRAIGHT = "straight"


class BrushType(StrEnum):
    ROUND = "round"
    FLAT = "flat"
    SOFT = "soft"


class CursorType(StrEnum):
    BRUSH = "brush"
    DRAG = "drag"
    ERASER = "eraser"


class EasingFunction(StrEnum):
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"


class EmotionalState(StrEnum):
    FOCUSED = "focused"
    NEUTRAL = "neutral"
    RELAXED = "relaxed"


class LayoutDirection(StrEnum):
    HORIZONTAL = "horizontal"
    VERTICAL = "vertical"
    DIAGONAL_UP = "diagonal_up"
    DIAGONAL_DOWN = "diagonal_down"


class Speed(StrEnum):
    ZERO = "zero"
    SLOW = "slow"
    NORMAL = "normal"
    FAST = "fast"


class VisibilityState(StrEnum):
    VISIBLE = "visible"
    HIDDEN = "hidden"


class TemporalViolationType(StrEnum):
    FRAME_SKIP = "FRAME_SKIP"
    EFFECT_BEFORE_CAUSE = "EFFECT_BEFORE_CAUSE"
    CIRCULAR_DEPENDENCY = "CIRCULAR_DEPENDENCY"
