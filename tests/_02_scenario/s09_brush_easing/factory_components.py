"""
Module: factory_components.py

Tujuan:
    Menyediakan factory untuk membangun komponen brush animasi (animator, easing function) untuk test s10.

Masalah:
    Duplikasi instantiasi komponen di test file mempersulit isolasi perubahan pada konfigurasi.

Solusi:
    Factory function yang menggunakan data_easing_config dan mengembalikan komponen yang siap ditest.
"""

from datetime import timedelta

from tests._00_foundation.domain_imports import (
    Action,
    Keyframe,
    MotionPath,
    TimelineEntity,
    Vector2,
)

from .data_easing_config import ACTIONS_CONFIG, FPS, SCENE_WIDTH


def create_easing_timeline() -> TimelineEntity:
    """Create timeline with actions for all easing types."""
    timeline = TimelineEntity()

    for cfg in ACTIONS_CONFIG:
        # Create a simple horizontal path for the reveal (from left to right)
        # Using cfg["y_pos"] as the base Y coordinate (aligned with layer center)
        y_pos = cfg.get("y_pos", 0.0)

        path = MotionPath(
            keyframes=[
                Keyframe(
                    timestamp=timedelta(0),
                    values={"position": Vector2(0, y_pos)},
                    frame_number=0,
                ),
                Keyframe(
                    timestamp=timedelta(seconds=cfg["duration"]),
                    values={"position": Vector2(SCENE_WIDTH, y_pos)},
                    frame_number=int(cfg["duration"] * FPS),
                ),
            ]
        )

        action = Action(
            layer_id=cfg["layer_id"],
            reveal_style=cfg["type"],
            start_time=cfg["start"],
            duration=cfg["duration"],
            target_position=cfg["payload"],
            easing_name=cfg["easing_name"],
            motion_path=path,
            metadata={"easing_name": cfg["easing_name"]},
        )
        timeline.calculate_add_action(action)

    return timeline
