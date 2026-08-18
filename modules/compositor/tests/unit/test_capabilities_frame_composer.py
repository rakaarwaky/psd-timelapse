"""Unit tests for the manifest-driven compositor handoff."""

import unittest

from PIL import Image, ImageDraw

from modules.compositor.src.capabilities_frame_composer import FrameComposer
from modules.compositor.src import utility_manifest_ui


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

    def test_compose_photoshop_ui_places_document_inside_reference_shell(self) -> None:
        document = Image.new("RGBA", (2, 2), (255, 0, 0, 255))

        composed = FrameComposer.compose_photoshop_ui(document, (1080, 1920))

        self.assertEqual(composed.size, (1080, 1920))
        self.assertNotEqual(composed.getpixel((20, 20)), (255, 0, 0, 255))
        self.assertGreater(composed.getpixel((526, 660))[0], 200)
        self.assertLess(composed.getpixel((526, 660))[1], 40)
        self.assertLess(composed.getpixel((526, 660))[2], 40)

    def test_compose_photoshop_ui_renders_imported_layer_thumbnails(self) -> None:
        document = Image.new("RGBA", (2, 2), (20, 20, 20, 255))
        layers = [
            {"name": "design left", "visible_range": [0, 30]},
            {"name": "mockup only hoodie", "visible_range": [0, 30]},
        ]
        layer_images = {
            "design left": ((0, 0, 2, 2), Image.new("RGBA", (2, 2), (255, 0, 0, 255))),
            "mockup only hoodie": ((0, 0, 2, 2), Image.new("RGBA", (2, 2), (0, 255, 0, 255))),
        }

        composed = FrameComposer.compose_photoshop_ui(
            document,
            (1080, 1920),
            layers=layers,
            layer_images=layer_images,
            frame_index=10,
        )

        self.assertGreater(composed.getpixel((125, 1570))[1], 180)
        self.assertLess(composed.getpixel((125, 1570))[0], 80)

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

        self.assertGreater(frame.getpixel((19, 1))[3], 200)
        self.assertLess(frame.getpixel((1, 1))[3], 40)

    def test_brush_reveal_is_clipped_to_static_mockup_silhouette(self) -> None:
        mockup = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
        for x in range(1, 3):
            for y in range(1, 3):
                mockup.putpixel((x, y), (20, 20, 20, 255))
        design = Image.new("RGBA", (4, 4), (255, 0, 0, 255))
        manifest_layers = [
            {
                "id": "mockup",
                "name": "mockup only hoodie",
                "animation_type": "none",
                "visible_range": [0, 4],
            },
            {
                "id": "design",
                "name": "design right",
                "animation_type": "brush",
                "motion": "horizontal",
                "source_direction": "right",
                "visible_range": [0, 4],
            },
        ]
        animator_layers = {
            "design": {
                "motion_keyframes": [{"frame": 0, "x": 960.0, "y": 540.0, "opacity": 0.0}],
                "brush_keyframes": [{"frame": 0, "pressure": 1.0, "size": 10.0, "opacity": 1.0}],
            }
        }

        frame = FrameComposer.compose_manifest_frame(
            {
                "mockup only hoodie": ((0, 0, 4, 4), mockup),
                "design right": ((0, 0, 4, 4), design),
            },
            manifest_layers,
            animator_layers,
            0,
            (4, 4),
        )

        self.assertEqual(frame.getpixel((0, 0))[3], 0)
        self.assertGreater(frame.getpixel((1, 1))[3], 0)

    def test_clip_progress_starts_after_reveal_and_reaches_full_mask(self) -> None:
        manifest_layer = {
            "visible_range": [90, 195],
            "clip_duration": 1.0,
        }

        self.assertEqual(FrameComposer._manifest_clip_progress(manifest_layer, 164), 0.0)
        self.assertEqual(FrameComposer._manifest_clip_progress(manifest_layer, 165), 0.0)
        self.assertAlmostEqual(
            FrameComposer._manifest_clip_progress(manifest_layer, 179), 14.0 / 29.0
        )
        self.assertEqual(FrameComposer._manifest_clip_progress(manifest_layer, 194), 1.0)

    def test_clip_mask_wipes_alpha_between_unclipped_and_full_clip(self) -> None:
        silhouette = Image.new("RGBA", (4, 4), (20, 20, 20, 0))
        for x in range(1, 3):
            for y in range(1, 3):
                silhouette.putpixel((x, y), (20, 20, 20, 255))
        design = Image.new("RGBA", (4, 4), (255, 0, 0, 255))
        silhouette_layer = ((0, 0, 4, 4), silhouette)

        unclipped = FrameComposer._clip_brush_to_silhouette(
            design, (0, 0), silhouette_layer, clip_progress=0.0
        )
        halfway = FrameComposer._clip_brush_to_silhouette(
            design, (0, 0), silhouette_layer, clip_progress=0.5
        )
        fully_clipped = FrameComposer._clip_brush_to_silhouette(
            design, (0, 0), silhouette_layer, clip_progress=1.0
        )

        self.assertEqual(unclipped.getpixel((0, 0))[3], 255)
        self.assertLess(halfway.getpixel((0, 0))[3], 50)
        self.assertGreater(halfway.getpixel((3, 3))[3], 100)
        self.assertEqual(fully_clipped.getpixel((0, 0))[3], 0)
        self.assertEqual(fully_clipped.getpixel((1, 1))[3], 255)

    def test_drag_clip_in_runs_after_object_reaches_final_position(self) -> None:
        mockup = Image.new("RGBA", (4, 4), (0, 0, 0, 0))
        for x in range(1, 3):
            for y in range(1, 3):
                mockup.putpixel((x, y), (20, 20, 20, 255))
        design = Image.new("RGBA", (4, 4), (0, 0, 255, 255))
        manifest_layers = [
            {
                "id": "mockup",
                "name": "mockup only hoodie",
                "animation_type": "none",
                "visible_range": [0, 34],
            },
            {
                "id": "design",
                "name": "design center",
                "animation_type": "drag",
                "motion": "vertical",
                "source_direction": "bottom",
                "visible_range": [0, 34],
                "clip_duration": 1.0,
            },
        ]
        animator_layers = {
            "design": {
                "motion_keyframes": [
                    {"frame": 0, "x": 960.0, "y": 540.0, "opacity": 1.0},
                    {"frame": 4, "x": 960.0, "y": 540.0, "opacity": 1.0},
                ]
            }
        }

        before_clip = FrameComposer.compose_manifest_frame(
            {
                "mockup only hoodie": ((0, 0, 4, 4), mockup),
                "design center": ((0, 0, 4, 4), design),
            },
            manifest_layers,
            animator_layers,
            3,
            (4, 4),
        )
        after_clip = FrameComposer.compose_manifest_frame(
            {
                "mockup only hoodie": ((0, 0, 4, 4), mockup),
                "design center": ((0, 0, 4, 4), design),
            },
            manifest_layers,
            animator_layers,
            33,
            (4, 4),
        )

        self.assertGreater(before_clip.getpixel((0, 0))[2], 200)
        self.assertEqual(after_clip.getpixel((0, 0))[3], 0)
        self.assertGreater(after_clip.getpixel((1, 1))[2], 200)

    def test_brush_cursor_frontier_follows_source_direction(self) -> None:
        left = utility_manifest_ui.brush_cursor_position(
            (10, 20), (100, 40), 0.25, "left", "horizontal"
        )
        right = utility_manifest_ui.brush_cursor_position(
            (10, 20), (100, 40), 0.25, "right", "horizontal"
        )

        self.assertEqual(left, (85.0, 40.0))
        self.assertEqual(right, (35.0, 40.0))

    def test_manifest_ui_draws_brush_ring_and_mouse_pointer(self) -> None:
        canvas = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        ring = utility_manifest_ui.draw_brush_cursor_ui(canvas, 80.0, 80.0, 12.0)
        pointer_canvas = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
        pointer = utility_manifest_ui.draw_mouse_pointer_ui(pointer_canvas, 20, 20)

        pointer_alpha = pointer.crop((20, 20, 68, 68)).getchannel("A")
        self.assertIsNotNone(pointer_alpha.getbbox())
        self.assertGreater(ring.getpixel((80, 68))[3], 0)

    def test_brush_cursor_radius_scales_to_artwork_dimensions(self) -> None:
        artwork_radius = utility_manifest_ui.brush_cursor_radius((145, 275), 10.0)
        larger_artwork_radius = utility_manifest_ui.brush_cursor_radius((130, 284), 10.0)
        tool_radius = utility_manifest_ui.brush_cursor_radius((20, 20), 40.0)

        self.assertAlmostEqual(artwork_radius, 77.0)
        self.assertAlmostEqual(larger_artwork_radius, 79.52)
        self.assertEqual(tool_radius, 20.0)

    def test_brush_reveal_has_organic_non_rectangular_frontier(self) -> None:
        artwork = Image.new("RGBA", (120, 80), (255, 0, 0, 255))

        partial = FrameComposer._apply_brush_reveal(
            artwork, 0.45, "horizontal", "left", 12.0
        )
        alpha_column = [partial.getpixel((54, y))[3] for y in range(80)]

        self.assertGreater(max(alpha_column), 0)
        self.assertLess(min(alpha_column), max(alpha_column))
        self.assertEqual(
            FrameComposer._apply_brush_reveal(
                artwork, 1.0, "horizontal", "left", 12.0
            ).getpixel((119, 79))[3],
            255,
        )

    def test_brush_reveal_direction_matches_source_direction(self) -> None:
        artwork = Image.new("RGBA", (120, 80), (255, 0, 0, 255))

        right_reveal = FrameComposer._apply_brush_reveal(
            artwork, 0.25, "horizontal", "right", 12.0
        )
        left_reveal = FrameComposer._apply_brush_reveal(
            artwork, 0.25, "horizontal", "left", 12.0
        )

        self.assertGreater(right_reveal.getpixel((8, 40))[3], 0)
        self.assertEqual(right_reveal.getpixel((112, 40))[3], 0)
        self.assertGreater(left_reveal.getpixel((112, 40))[3], 0)
        self.assertEqual(left_reveal.getpixel((8, 40))[3], 0)

    def test_camera_motion_without_manifest_remains_locked(self) -> None:
        source = Image.new("RGBA", (32, 24), (20, 40, 80, 255))

        first = FrameComposer.apply_camera_motion(source, 0, 330, (32, 24))
        last = FrameComposer.apply_camera_motion(source, 329, 330, (32, 24))

        self.assertEqual(first, source)
        self.assertEqual(last, source)
        self.assertEqual(first, last)

    def test_camera_motion_follows_active_layer_with_close_up(self) -> None:
        source = Image.new("RGBA", (100, 100), (20, 40, 80, 255))
        ImageDraw.Draw(source).rectangle((70, 20, 90, 40), fill=(255, 0, 0, 255))
        layer_images = {
            "design": ((70, 20, 90, 40), Image.new("RGBA", (20, 20), (255, 0, 0, 255)))
        }
        manifest_layers = [
            {
                "id": "design",
                "name": "design",
                "animation_type": "brush",
                "source_direction": "left",
                "visible_range": [0, 10],
            }
        ]
        animator_layers = {
            "design": {
                "brush_keyframes": [
                    {"frame": 0, "pressure": 0.0, "size": 20.0, "opacity": 1.0},
                    {"frame": 10, "pressure": 1.0, "size": 20.0, "opacity": 1.0},
                ]
            }
        }

        focused = FrameComposer.apply_camera_motion(
            source,
            5,
            11,
            (100, 100),
            manifest_layers=manifest_layers,
            layer_images=layer_images,
            animator_layers=animator_layers,
        )

        self.assertNotEqual(focused, source)
        self.assertEqual(focused.size, source.size)

    def test_drag_pointer_stays_until_final_motion_frame(self) -> None:
        layer_images = {
            "design center": ((0, 0, 20, 20), Image.new("RGBA", (20, 20), (0, 0, 0, 255)))
        }
        manifest_layers = [
            {
                "id": "design",
                "name": "design center",
                "animation_type": "drag",
                "visible_range": [0, 120],
                "clip_duration": 1.0,
            }
        ]
        animator_layers = {
            "design": {
                "motion_keyframes": [
                    {"frame": 90, "x": 960.0, "y": 540.0, "opacity": 1.0},
                    {"frame": 120, "x": 960.0, "y": 540.0, "opacity": 1.0},
                ]
            }
        }

        visible_at_final_motion = utility_manifest_ui.apply_manifest_ui(
            Image.new("RGBA", (120, 120), (0, 0, 0, 0)),
            layer_images,
            manifest_layers,
            animator_layers,
            90,
            as_float=FrameComposer.as_float,
            motion_keyframe=FrameComposer._manifest_motion_keyframe,
            brush_progress=FrameComposer._manifest_brush_progress,
        )
        hidden_at_clip_start = utility_manifest_ui.apply_manifest_ui(
            Image.new("RGBA", (120, 120), (0, 0, 0, 0)),
            layer_images,
            manifest_layers,
            animator_layers,
            91,
            as_float=FrameComposer.as_float,
            motion_keyframe=FrameComposer._manifest_motion_keyframe,
            brush_progress=FrameComposer._manifest_brush_progress,
        )

        self.assertIsNotNone(visible_at_final_motion.getchannel("A").getbbox())
        self.assertIsNone(hidden_at_clip_start.getchannel("A").getbbox())
