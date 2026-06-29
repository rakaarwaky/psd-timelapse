"""
Module: shared.animator

Tujuan:
    Menyediakan shared types untuk animator feature (brush, drag, animation entities/events).

Masalah:
    Animator types perlu diakses oleh module animator dan module lain yang membutuhkan
    animation/brush/drag types.

Solusi:
    Mendefinisikan shared types dengan naming convention AES di subfolder animator.
"""

from .taxonomy_animator_vo import (
    BrushSize,
    BrushPressure,
    BrushOpacity,
    DragSpeed,
    DragDistance,
    DragOffset,
)
from .taxonomy_animator_entity import (
    RevealMaskEntity,
    BrushEntity,
    DragEntity,
)
from .taxonomy_animator_event import (
    AnimationStartedEvent,
    BrushStrokeAnimatedEvent,
    DragAnimatedEvent,
    KeyframeInterpolatedEvent,
    AnimationCompletedEvent,
    AnimationFailedEvent,
)
from .taxonomy_animator_error import *
from .contract_animator_protocol import *
from .contract_animate_brush_protocol import *
from .contract_animate_drag_protocol import *
from .contract_generate_drag_path_protocol import *

__all__ = [
    # Value Objects
    "BrushSize",
    "BrushPressure",
    "BrushOpacity",
    "DragSpeed",
    "DragDistance",
    "DragOffset",
    # Entities
    "RevealMaskEntity",
    "BrushEntity",
    "DragEntity",
    # Events
    "AnimationStartedEvent",
    "BrushStrokeAnimatedEvent",
    "DragAnimatedEvent",
    "KeyframeInterpolatedEvent",
    "AnimationCompletedEvent",
    "AnimationFailedEvent",
]
