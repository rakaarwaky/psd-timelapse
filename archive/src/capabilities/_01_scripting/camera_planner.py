"""
Module: camera_planner.py

Tujuan:
    Perencanaan pergerakan kamera berdasarkan komposisi layer PSD.

Masalah:
    Menentukan fokus visual dan pergerakan (zoom/pan) secara otomatis dari layer-layer yang ada dalam dokumen PSD.

Solusi:
    Menganalisis posisi layer 'subjek' dan menghasilkan rencana pergerakan kamera (keyframes) yang estetik.
"""

from __future__ import annotations

from src.core._02_capabilities._01_scripting.scripting_protocol import (
    CameraAction,
    CameraType,
    EasingFunction,
    ViewportEntity,
    WorldEntity,
)


def plan_smooth_camera_move(
    source: ViewportEntity,
    target: WorldEntity,
    camera_type: CameraType = CameraType.FREE,
    duration: float = 2.0,
) -> CameraAction:
    """
    Plan a smooth camera transition between spatial entities.
    """
    # Functional integration of camera and spatial taxonomy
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
    """
    Calculate the optimal viewport bounds for a given world entity.
    """
    # Placeholder for complex spatial math using taxonomy objects
    return ViewportEntity(
        id="auto_viewport",
        width=1920,
        height=1080,
    )
