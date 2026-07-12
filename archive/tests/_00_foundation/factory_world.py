"""
Module: factory_world.py

Tujuan:
    Menyediakan factory untuk membangun world state (canvas, layer arrangement, timeline) yang digunakan sebagai starting point test skenario.

Masalah:
    World state yang diinisialisasi berbeda di setiap test menyebabkan hasil yang tidak konsisten dan sulit di-debug.

Solusi:
    Factory function yang menghasilkan world state deterministik dengan konfigurasi yang dapat di-override.
"""

from typing import Any


def create_mock_world() -> Any:
    """Create a mock WorldEntity."""
    try:
        from tests._00_foundation.domain_imports import (  # noqa: PLC0415
            Dimensions,
            SceneEntity,
            TimelineEntity,
            WorldEntity,
        )

        dimensions = Dimensions(1920, 1080)
        scene = SceneEntity(layers=[])
        timeline = TimelineEntity(duration=10.0)

        return WorldEntity(
            dimensions=dimensions,
            scene=scene,
            timeline=timeline,
        )
    except ImportError:
        return None


def create_mock_scene() -> Any:
    """Create a mock SceneEntity."""
    try:
        from tests._00_foundation.domain_imports import SceneEntity  # noqa: PLC0415

        return SceneEntity(layers=[])
    except ImportError:
        return None
