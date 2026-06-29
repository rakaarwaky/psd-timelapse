"""
Module: plan_smart_action.py

Tujuan:
    Menyediakan abstraksi aksi tingkat tinggi untuk automation.

Masalah:
    Otomasi aksi masih berbasis rule procedural tanpa objek domain
    SmartAction yang membawa metadata AI analysis.

Solusi:
    SmartActionPlanner memproduksi SmartAction taxonomy yang
    membawa confidence score, path direction, dan konteks AI.
"""

from __future__ import annotations

import typing
from typing import Any

if typing.TYPE_CHECKING:
    from src.core._02_capabilities._01_scripting.scripting_protocol import (
        CameraAction,
        LayerTransition,
        SmartAction,
        ViewportEntity,
        WorldEntity,
    )

from src.core._02_capabilities._01_scripting.scripting_protocol import (
    EasingFunction,
    LayerTransition,
    ViewportEntity,
    WorldEntity,
)


def plan_smart_action(
    layer_id: str,
    reveal_style: str = "brush",
    duration: float = 2.0,
    direction: str = "horizontal",
    confidence: float = 1.0,
) -> "SmartAction":
    """
    Buat SmartAction taxonomy dengan metadata AI.
    """

    from src.core._02_capabilities._01_scripting.scripting_protocol import (
        Action,
        ActionType,
        PathDirection,
        SmartAction,
    )

    # Functional Activation: Register as a generic Action first
    _base_action = Action(
        action_type=ActionType.BRUSH,  # Using ActionType enum
        layer_id=layer_id,
        duration=duration,
    )

    return SmartAction(
        layer_id=layer_id,
        reveal_style=reveal_style,
        duration=duration,
        path_direction=PathDirection(direction),
        confidence_score=confidence,
        is_auto_generated=True,
    )


def downgrade_action(smart: SmartAction) -> Any:
    """Strip metadata AI, kembalikan base TimelineAction."""
    return smart.downgrade_to_action()


def plan_camera_move(
    target_entity: ViewportEntity | WorldEntity,
    action_type: str = "pan",
    duration: float = 2.0,
) -> CameraAction:
    """
    Plan a camera translation or zoom action.
    """
    from src.core._02_capabilities._01_scripting.scripting_protocol import (
        CameraAction,
    )

    # Functional activation of camera taxonomy
    return CameraAction(
        target_id=str(getattr(target_entity, "id", "viewport")),
        action_type=action_type,
        duration=duration,
        easing=EasingFunction.EASE_IN_OUT,
    )


def create_motion_sequence(
    layer_id: str, transition: LayerTransition
) -> list[SmartAction]:
    """
    Create a sequence of actions based on a layer transition.
    """
    # Functional activation of transition and motion symbols
    action = plan_smart_action(
        layer_id=layer_id,
        reveal_style=str(getattr(transition, "reveal_type", "fade")),
        duration=getattr(transition, "duration", 1.0),
    )
    return [action]


def is_confident_action(smart: SmartAction) -> bool:
    """Cek apakah AI confident dengan aksi ini (>80%)."""
    return getattr(smart, "confidence_score", 0.0) > 0.8


__all__ = [
    "plan_smart_action",
    "downgrade_action",
    "is_confident_action",
    "plan_camera_move",
    "create_motion_sequence",
]
