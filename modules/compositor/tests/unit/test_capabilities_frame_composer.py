"""Unit tests for the manifest-driven compositor handoff."""

import unittest

from PIL import Image

from modules.compositor.src.capabilities_frame_composer import FrameComposer


class TestFrameComposer(unittest.TestCase):
    """Verify compositor behavior at the animator manifest boundary."""

    def test_compose_manifest_frame_applies_animator_opacity(self) -> None:
        layer_image = Image.new("RGBA", (2, 2), (255, 0, 0, 255))
        layer_images = {"design": ((0, 0, 2, 2), layer_image)}
        manifest_layers = [
            {"id": "design", "name": "design", "visible_range": [0, 2]}
        ]
        animator_layers = {
            "design": {
                "motion_keyframes": [
                    {"frame": 0, "opacity": 0.5},
                    {"frame": 1, "opacity": 1.0},
                ]
            }
        }

        half_visible = FrameComposer.compose_manifest_frame(
            layer_images, manifest_layers, animator_layers, 0, (2, 2)
        )
        fully_visible = FrameComposer.compose_manifest_frame(
            layer_images, manifest_layers, animator_layers, 1, (2, 2)
        )

        self.assertEqual(half_visible.getpixel((0, 0))[3], 127)
        self.assertEqual(fully_visible.getpixel((0, 0))[3], 255)

    def test_compose_manifest_frame_skips_inactive_layer(self) -> None:
        layer_image = Image.new("RGBA", (2, 2), (0, 255, 0, 255))

        frame = FrameComposer.compose_manifest_frame(
            {"design": ((0, 0, 2, 2), layer_image)},
            [{"id": "design", "name": "design", "visible_range": [1, 2]}],
            {"design": {"motion_keyframes": [{"frame": 1, "opacity": 1.0}]}},
            0,
            (2, 2),
        )

        self.assertEqual(frame.getpixel((0, 0))[3], 0)
