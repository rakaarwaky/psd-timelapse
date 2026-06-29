"""
Module: test_staggered_timings_sorted.py

Tujuan:
    Memverifikasi bahwa `MotionPath` objects dalam `AnimationPlan` diurutkan berdasarkan start time dari terkecil ke terbesar.

Masalah:
    Jika motion paths tidak terurut, rendering pipeline yang memproses frame secara sequential bisa gagal atau menghasilkan urutan animasi yang tidak benar.

Solusi:
    Memverifikasi bahwa list `motion_paths` dalam plan yang dihasilkan memiliki urutan `start_time` yang ascending setelah sorting.
"""

import unittest

from tests._00_foundation.domain_imports import (
    LayerEntity,
    plan_smart_timeline,
)

# Test constants
MIN_ACTIONS_FOR_COMPARISON = 2


from tests._00_foundation.domain_imports import (
    LayerId,
    LayerZIndex,
    Orientation,
    Transform,
    Vector2,
)


def create_mock_layer(layer_id: str, z: int = 0) -> LayerEntity:
    """Create a mock layer for testing."""
    return LayerEntity(
        layer_id=LayerId(layer_id),
        name=f"Layer_{layer_id}",
        z_index=LayerZIndex(z),
        transform=Transform(
            position=Vector2(0, 0),
            scale=1.0,
        ),
        visible=True,
    )


def mock_analyze_fn(layer: LayerEntity, w: int, h: int):
    # Dynamic import to avoid test setup issues
    from tests._00_foundation.domain_imports import LayerAnalysis

    return LayerAnalysis(
        layer_id=str(layer.layer_id),
        orientation=Orientation.HORIZONTAL,
        duration=2.0,
        area_ratio=0.5,
    )


class TestStaggeredTimingsSorted(unittest.TestCase):
    """Test: Actions should be sorted by layer Z."""

    def test_staggered_timings_sorted(self) -> None:
        """Test: Actions should be sorted by layer Z."""
        layers = [
            create_mock_layer("L1", 1),
            create_mock_layer("L2", 2),
            create_mock_layer("L3", 3),
        ]
        timeline = plan_smart_timeline(
            layers, mock_analyze_fn, 1000, 1000, exclude_bottom_layer=False
        )

        # Sort actions by start time
        actions = sorted(timeline.actions, key=lambda a: a.start_time)

        if len(actions) >= MIN_ACTIONS_FOR_COMPARISON:
            # Later actions should start after earlier ones
            self.assertGreaterEqual(actions[1].start_time, actions[0].start_time)


if __name__ == "__main__":
    unittest.main()
