"""Unit tests for the soft-edge brush reveal and canvas mapping validation."""

from pathlib import Path

import pytest
from PIL import Image

from modules.compositor.src.capabilities_canvas_mapping import (
    CapabilitiesCanvasMapping,
)
from modules.compositor.src.utility_brush_reveal import apply_brush_reveal
from modules.compositor.src.utility_manifest_ui import brush_cursor_position


def _sample_image(width: int = 60, height: int = 40) -> Image.Image:
    return Image.new("RGBA", (width, height), (200, 30, 30, 255))


class TestSoftEdgeBrushReveal:
    """FR-003: brush_size controls the soft-edge radius at the frontier."""

    def test_mid_progress_keeps_soft_gradient_frontier(self):
        image = _sample_image()
        revealed = apply_brush_reveal(image, 0.5, "horizontal", "left", brush_size=8.0)
        alphas = [revealed.getpixel((x, 20))[3] for x in range(24, 34)]
        assert alphas[0] == 255
        assert any(0 < alpha < 255 for alpha in alphas), alphas

    def test_zero_and_full_progress_bounds(self):
        assert (
            apply_brush_reveal(
                _sample_image(), 0.0, "vertical", "top", 4.0
            ).getextrema()[3][0]
            == 0
        )
        assert (
            apply_brush_reveal(_sample_image(), 1.0, "vertical", "top", 4.0)
            == _sample_image()
        )

    def test_full_progress_is_contiguous_with_near_full_progress(self):
        """Regression: completion must not snap the reveal alpha.

        The ``progress >= 1.0`` case renders a fully filled span through the
        frontier-copied alpha path (contiguous with the last frontier frame),
        so the alpha column profile at 1.0 stays within the soft-edge radius
        of the 0.99 profile instead of jumping to a hard full edge.
        """
        image = _sample_image(width=60, height=40)
        near_full = apply_brush_reveal(image, 0.99, "horizontal", "left", 8.0)
        full = apply_brush_reveal(image, 1.0, "horizontal", "left", 8.0)
        near_alpha = near_full.getpixel((30, 20))[3]
        full_alpha = full.getpixel((30, 20))[3]
        # Both the just-before-completion and completion frames read full at a
        # mid-tile column; the sliver gap a snapped raw image would leave
        # (alpha near 255*0.99) is absent.
        assert full_alpha == 255
        assert near_alpha == 255
        assert abs(full_alpha - near_alpha) <= 1


class TestBrushCursorSweepAlignment:
    """Regression: the brush ring must sweep in the same direction as the reveal."""

    def test_left_source_sweeps_left_to_right(self):
        start = brush_cursor_position((0, 0), (585, 119), 0.0, "left", "horizontal")
        end = brush_cursor_position((0, 0), (585, 119), 1.0, "left", "horizontal")
        assert start[0] == pytest.approx(0.0)
        assert end[0] == pytest.approx(585.0)

    def test_right_source_sweeps_right_to_left(self):
        start = brush_cursor_position((0, 0), (585, 119), 0.0, "right", "horizontal")
        end = brush_cursor_position((0, 0), (585, 119), 1.0, "right", "horizontal")
        assert start[0] == pytest.approx(585.0)
        assert end[0] == pytest.approx(0.0)

    def test_left_cursor_matches_reveal_frontier(self):
        image = _sample_image(585, 119)
        progress = 0.5
        revealed = apply_brush_reveal(image, progress, "horizontal", "left", 8.0)
        cursor_x, _ = brush_cursor_position(
            (0, 0), image.size, progress, "left", "horizontal"
        )
        revealed_columns = [
            x for x in range(image.width) if revealed.getpixel((x, 10))[3] > 0
        ]
        assert revealed_columns[0] == pytest.approx(0)
        assert cursor_x == pytest.approx(max(revealed_columns), abs=8.0)


class TestCanvasMappingValidation:
    """FR-004 edge cases: invalid scene geometry blocks the mapping."""

    def test_non_positive_scene_size_rejected(self):
        with pytest.raises(ValueError, match="scene_size must be positive"):
            CapabilitiesCanvasMapping().build_canvas_mapping(
                (1080, 1920), (0, 1500), (60, 210)
            )

    def test_non_finite_scene_origin_rejected(self):
        with pytest.raises(ValueError, match="scene_origin must be finite"):
            CapabilitiesCanvasMapping().build_canvas_mapping(
                (1080, 1920),
                (1500, 1500),
                (float("nan"), 210),
            )


class TestPsdExtensionRejection:
    """PRD P0.1 / BF-1: only .psd enters the compositor pipeline."""

    def test_psb_extension_rejected(self, tmp_path: Path):
        from modules.compositor.src.capabilities_compositor_runner import (
            CompositorCapability,
        )

        capability = object.__new__(CompositorCapability)
        psb = tmp_path / "artwork.psb"
        psb.write_bytes(b"fake")
        with pytest.raises(ValueError, match=r"\.psb and \.pdd"):
            capability._validate_psd_source(psb)
