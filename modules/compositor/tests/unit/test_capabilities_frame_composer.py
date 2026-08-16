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

    def test_compose_manifest_frame_applies_motion_offset_and_holds_final_state(self) -> None:
        layer_image = Image.new("RGBA", (2, 2), (255, 0, 0, 255))
        layer_images = {"design": ((1, 1, 3, 3), layer_image)}
        manifest_layers = [
            {"id": "design", "name": "design", "visible_range": [1, 3]}
        ]
        animator_layers = {
            "design": {
                "motion_keyframes": [
                    {"frame": 1, "x": 960.0, "y": 540.0, "opacity": 1.0},
                    {"frame": 2, "x": 962.0, "y": 540.0, "opacity": 1.0},
                ]
            }
        }

        before_reveal = FrameComposer.compose_manifest_frame(
            layer_images, manifest_layers, animator_layers, 0, (6, 4)
        )
        during_reveal = FrameComposer.compose_manifest_frame(
            layer_images, manifest_layers, animator_layers, 2, (6, 4)
        )
        after_reveal = FrameComposer.compose_manifest_frame(
            layer_images, manifest_layers, animator_layers, 3, (6, 4)
        )

        self.assertEqual(before_reveal.getpixel((1, 1))[3], 0)
        self.assertEqual(during_reveal.getpixel((1, 1))[3], 0)
        self.assertEqual(during_reveal.getpixel((3, 1))[3], 255)
        self.assertEqual(after_reveal.getpixel((3, 1))[3], 255)

    def test_prepare_canvas_fits_complete_psd_without_horizontal_crop(self) -> None:
        source = Image.new("RGBA", (6, 2), (0, 0, 0, 0))
        for x in range(2):
            for y in range(2):
                source.putpixel((x, y), (0, 0, 255, 255))
        for x in range(4, 6):
            for y in range(2):
                source.putpixel((x, y), (255, 0, 0, 255))

        prepared = FrameComposer.prepare_canvas(source, (4, 8))

        self.assertEqual(prepared.size, (4, 8))
        left_pixel = prepared.getpixel((0, 3))
        right_pixel = prepared.getpixel((3, 3))
        self.assertGreater(left_pixel[2], 200)
        self.assertLess(left_pixel[0], 40)
        self.assertGreater(right_pixel[0], 200)
        self.assertLess(right_pixel[2], 40)
        self.assertEqual(prepared.getpixel((0, 0))[3], 0)

    def test_brush_reveal_uses_directional_mask_not_opacity_fade(self) -> None:
        layer_image = Image.new("RGBA", (20, 4), (255, 0, 0, 255))
        manifest_layers = [
            {
                "id": "design",
                "name": "design",
                "animation_type": "brush",
                "motion": "horizontal",
                "source_direction": "left",
                "visible_range": [0, 2],
            }
        ]
        animator_layers = {
            "design": {
                "motion_keyframes": [
                    {"frame": 0, "x": 960.0, "y": 540.0, "opacity": 0.0},
                    {"frame": 1, "x": 960.0, "y": 540.0, "opacity": 0.0},
                ],
                "brush_keyframes": [
                    {"frame": 0, "pressure": 0.0, "size": 10.0, "opacity": 1.0},
                    {"frame": 1, "pressure": 0.5, "size": 10.0, "opacity": 1.0},
                ],
            }
        }

        frame = FrameComposer.compose_manifest_frame(
            {"design": ((0, 0, 20, 4), layer_image)},
            manifest_layers,
            animator_layers,
            1,
            (20, 4),
        )

        self.assertGreater(frame.getpixel((1, 1))[3], 200)
        self.assertLess(frame.getpixel((19, 1))[3], 40)
