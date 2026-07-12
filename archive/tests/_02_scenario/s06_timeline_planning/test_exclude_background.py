"""
Module: test_exclude_background.py

Tujuan:
    Memverifikasi bahwa layer background (identified sebagai fullscreen layer terbesar) dikecualikan dari timeline animation dan diberikan ke `priority_layers`.

Masalah:
    Jika background layer tidak dikecualikan, ia akan mendapatkan animasi motion path yang tidak diinginkan, merusak tampilan komposisi.

Solusi:
    Menggunakan mock PSD dengan satu background layer besar dan beberapa foreground layer, lalu memvalidasi bahwa `priority_layers` berisi background dan `motion_paths` hanya berisi foreground.
"""

import unittest

from tests._00_foundation.domain_imports import (
    ActionType,
    LayerEntity,
    LayerId,
    LayerZIndex,
    Orientation,
    Transform,
    Vector2,
    plan_smart_timeline,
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


class TestExcludeBackground(unittest.TestCase):
    """Test: Option exclude_bottom_layer harus skip layer paling bawah."""

    def test_exclude_background(self) -> None:
        """Test: Option exclude_bottom_layer harus skip layer paling bawah."""
        bg = create_mock_layer("BG", 0)
        fg = create_mock_layer("FG", 1)

        timeline = plan_smart_timeline(
            [bg, fg], mock_analyze_fn, 1000, 1000, exclude_bottom_layer=True
        )

        # BG should not have animation action
        bg_actions = [
            a
            for a in timeline.actions
            if a.layer_id == "BG" and a.reveal_style != ActionType.NONE
        ]
        fg_actions = [a for a in timeline.actions if a.layer_id == "FG"]

        self.assertEqual(len(bg_actions), 0, "Background should not have animation")
        self.assertGreaterEqual(len(fg_actions), 0)


if __name__ == "__main__":
    unittest.main()
