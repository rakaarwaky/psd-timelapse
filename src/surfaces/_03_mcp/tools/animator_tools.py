"""
MCP Tools for Animator Capability.

Tujuan:
    Mengekspos fungsionalitas AnimatorAgent ke klien MCP/LLM.
Masalah:
    LLM memerlukan antarmuka JSON-friendly untuk mengakses motion path dan easing.
Solusi:
    Bridge pattern yang memanggil metode Agent nyata lalu mengembalikan dict.
"""

import dataclasses
from typing import Any, Dict

from src.bootstrap._00_foundation.app_orchestrator import app_orchestrator


async def calculate_motion_path(
    start_x: float, start_y: float, end_x: float, end_y: float, duration_frames: int
) -> Dict[str, Any]:
    """Generate a Bézier motion path between two points via AnimatorAgent."""
    animator = app_orchestrator.get_capability("animator")
    if not animator:
        return {"status": "error", "message": "Animator capability not initialized"}

    try:
        path = animator.create_animation_path(
            start_pos=(start_x, start_y),
            end_pos=(end_x, end_y),
            duration_frames=duration_frames,
        )
        # Serialize path to JSON-friendly format
        if path and hasattr(path, "__dataclass_fields__"):
            return {"status": "success", "path": dataclasses.asdict(path)}
        elif path:
            return {
                "status": "success",
                "path_type": type(path).__name__,
                "duration_frames": duration_frames,
                "start": {"x": start_x, "y": start_y},
                "end": {"x": end_x, "y": end_y},
            }
        return {"status": "error", "message": "Path generation returned empty result"}
    except Exception as e:
        return {"status": "error", "message": str(e)}


async def configure_easing(easing_type: str) -> Dict[str, Any]:
    """Validate and describe an easing curve type for animation.

    Supported types: linear, ease_in, ease_out, ease_in_out, cubic_bezier.
    """
    animator = app_orchestrator.get_capability("animator")
    if not animator:
        return {"status": "error", "message": "Animator capability not initialized"}

    supported = ["linear", "ease_in", "ease_out", "ease_in_out", "cubic_bezier"]
    if easing_type.lower() not in supported:
        return {
            "status": "error",
            "message": f"Unknown easing type '{easing_type}'. Supported: {supported}",
        }

    return {
        "status": "success",
        "easing_type": easing_type,
        "message": f"Easing '{easing_type}' is valid and ready for use",
    }


async def calculate_timeline(plan_id: str) -> Dict[str, Any]:
    """Calculate a full animation timeline from a plan.

    This delegates to AnimatorAgent.calculate_timeline() which converts
    a narrative plan into a structured Timeline with causality validation.
    """
    animator = app_orchestrator.get_capability("animator")
    if not animator:
        return {"status": "error", "message": "Animator capability not initialized"}

    try:
        timeline = animator.calculate_timeline(plan=plan_id, world_id=plan_id)
        if timeline and hasattr(timeline, "__dataclass_fields__"):
            return {"status": "success", "timeline": dataclasses.asdict(timeline)}
        elif timeline:
            return {
                "status": "success",
                "timeline_type": type(timeline).__name__,
                "message": "Timeline calculated successfully",
            }
        return {"status": "error", "message": "Timeline calculation returned empty"}
    except Exception as e:
        return {"status": "error", "message": str(e)}
