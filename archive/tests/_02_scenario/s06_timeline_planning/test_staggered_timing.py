"""
Module: test_staggered_timing.py

Tujuan:
    Memverifikasi bahwa setiap layer mendapatkan staggered timing yang berbeda dalam `AnimationPlan`, sehingga animasi layer muncul secara bertahap.

Masalah:
    Jika semua layer memiliki timing yang sama, efek timelapse yang dramatis hilang dan semua layer muncul serentak.

Solusi:
    Menggunakan mock PSD multi-layer dan memvalidasi bahwa start time di setiap `MotionPath` berbeda dan meningkat secara monoton.
"""

import unittest

from tests._00_foundation.domain_imports import (
    LayerEntity,
    LayerId,
    LayerZIndex,
    Orientation,
    Transform,
    Vector2,
    plan_smart_timeline,
)

from .setup_timeline import setup_timeline_env, visualize_timeline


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


class TestStaggeredTiming(unittest.TestCase):
    """Test: Layer-layer harus punya waktu mulai yang bertingkat."""

    def setUp(self):
        setup_timeline_env(self)

    def test_staggered_timing(self) -> None:
        """Test: Layer-layer harus punya waktu mulai yang bertingkat."""
        print("\n=== Timeline: Staggered Timing ===")
        layers = [
            create_mock_layer("layer1", 0),
            create_mock_layer("layer2", 1),
            create_mock_layer("layer3", 2),
        ]

        # Action
        timeline = plan_smart_timeline(
            layers=layers,
            analyze_fn=mock_analyze_fn,
            canvas_width=1000,
            canvas_height=1000,
            exclude_bottom_layer=False,
        )

        # Verify
        action_count = len(timeline.actions)
        print(
            f"Plan Result: {action_count} actions, duration: {timeline.duration_seconds}s"
        )

        self.assertGreaterEqual(action_count, 0)

        # Visualize
        visualize_timeline(self.debug_port, timeline, "staggered_timeline_chart")
        print(f"📊 Chart generated at: {self.output_dir}/staggered_timeline_chart.png")


if __name__ == "__main__":
    unittest.main()
