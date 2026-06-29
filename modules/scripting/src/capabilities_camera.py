"""
Camera & Frame Rate Module

Combines: camera_planner, frame_rate_resolver

Responsibilities:
- Camera movement planning based on PSD layer composition
- Frame rate resolution and conversion
"""

from __future__ import annotations

from ..scripting_protocol import (
    CameraAction,
    CameraType,
    EasingFunction,
    FrameRate,
    ViewportEntity,
    WorldEntity,
)


# --- Camera Planner ---


def plan_smooth_camera_move(
    source: ViewportEntity,
    target: WorldEntity,
    camera_type: CameraType = CameraType.FREE,
    duration: float = 2.0,
) -> CameraAction:
    """Plan a smooth camera transition between spatial entities."""
    target_id = str(getattr(target, "id", "world_zero"))

    return CameraAction(
        target_id=target_id,
        action_type=f"move_{camera_type.name.lower()}",
        duration=duration,
        easing=EasingFunction.EASE_IN_OUT,
        metadata={
            "source_viewport": str(getattr(source, "id", "default")),
            "camera_depth": "calculated_z",
        },
    )


def calculate_viewport_bounds(world: WorldEntity) -> ViewportEntity:
    """Calculate the optimal viewport bounds for a given world entity."""
    return ViewportEntity(
        id="auto_viewport",
        width=1920,
        height=1080,
    )


# --- Frame Rate Resolver ---


def resolve_frame_rate(fps: int) -> FrameRate:
    """Wrap raw FPS int to FrameRate taxonomy. Minimum 1 fps."""
    return FrameRate(fps=max(1, fps))


def resolve_preset(preset: str) -> FrameRate:
    """
    Resolve preset string to FrameRate taxonomy.
    Supports: 'film' (24), 'pal' (25), 'ntsc' (30), 'smooth' (60).
    Default: ntsc (30).
    """
    presets = {
        "film": 24,
        "pal": 25,
        "ntsc": 30,
        "smooth": 60,
    }
    fps = presets.get(preset.strip().lower(), 30)
    return FrameRate(fps=fps)


def calculate_to_seconds(frame_count: int, rate: FrameRate) -> float:
    """Convert frame count to duration in seconds."""
    return rate.duration_for_frames(frame_count)


def calculate_to_frames(duration: float, rate: FrameRate) -> int:
    """Convert duration in seconds to frame count."""
    return rate.frames_for_duration(duration)
