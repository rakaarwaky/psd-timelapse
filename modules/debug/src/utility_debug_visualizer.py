"""Stateless debug rendering primitives for checkerboards and safe-area grids."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Final

from PIL import Image, ImageDraw

from modules.compositor.src.taxonomy_compositor_constant import (
    DEBUG_CENTER_CROSS,
    DEBUG_CHECKER_DARK,
    DEBUG_CHECKER_LIGHT,
    DEBUG_INK,
    DEBUG_INK_SOFT,
    DEBUG_OUTPUT_BORDER_WIDTH,
    DEBUG_PLATE_FILL,
    DEBUG_REGION_OUTLINES,
    DEBUG_SAFE_AREA_GRID,
    DEBUG_SAFE_AREA_LINE,
    DEBUG_SHEET_BACKDROP,
    SAFE_GRID_DIVISIONS,
    TILE_SIZE,
)
from modules.shared.src.taxonomy_common_constant import FPS

# Default padding between a region rectangle's top-left corner and its label
# plate — the offset used when a caller states no explicit placement.
_REGION_LABEL_DEFAULT_OFFSET: Final[tuple[int, int]] = (8, 8)
_REGION_LABELS: Final = (
    ("header", "HEADER SAFE AREA", (8, 70)),
    ("left_toolbar", "LEFT TOOLBAR", (8, 20)),
    ("right_toolbar", "RIGHT SIDEBAR", (8, 20)),
    ("document_viewport", "DOCUMENT VIEWPORT", (10, 10)),
    ("document_safe", "DESIGN SAFE AREA", (10, 48)),
    ("layers_panel", "LAYERS PANEL / FOOTER", (8, 8)),
)


def infer_scene_bounds(
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], Any]],
) -> tuple[tuple[int, int], tuple[int, int]]:
    """Compute combined bounding box and top-left origin across extracted layers."""
    if not layer_images:
        raise ValueError("Cannot infer scene space without extracted layers")
    bounds = [
        (int(data[0][0]), int(data[0][1]), int(data[0][2]), int(data[0][3]))
        for data in layer_images.values()
    ]
    return _bounds_size_and_origin(bounds)


def _bounds_size_and_origin(
    bounds: list[tuple[int, int, int, int]],
) -> tuple[tuple[int, int], tuple[int, int]]:
    """Return size and origin from a list of bounding boxes."""
    left = min(item[0] for item in bounds)
    top = min(item[1] for item in bounds)
    right = max(item[2] for item in bounds)
    bottom = max(item[3] for item in bounds)
    return (right - left, bottom - top), (left, top)


def checkerboard(size: tuple[int, int], tile_size: int = TILE_SIZE) -> Image.Image:
    """Create an opaque checkerboard debug surface for alpha visibility auditing."""
    image = Image.new("RGBA", size, DEBUG_CHECKER_LIGHT)
    draw = ImageDraw.Draw(image)
    for top in range(0, size[1], tile_size):
        for left in range(0, size[0], tile_size):
            if ((left // tile_size) + (top // tile_size)) % 2:
                draw.rectangle(
                    (left, top, left + tile_size - 1, top + tile_size - 1),
                    fill=DEBUG_CHECKER_DARK,
                )
    return image


def _region_label(
    draw: ImageDraw.ImageDraw,
    rect: tuple[int, int, int, int],
    label: str,
    color: tuple[int, int, int, int],
    offset: tuple[int, int] = _REGION_LABEL_DEFAULT_OFFSET,
) -> None:
    left, top = rect[0] + offset[0], rect[1] + offset[1]
    label_width = max(120, len(label) * 11 + 22)
    label_height = 28
    draw.rounded_rectangle(
        (left, top, left + label_width, top + label_height),
        radius=6,
        fill=DEBUG_PLATE_FILL,
        outline=color,
        width=2,
    )
    draw.text((left + 10, top + 7), label, fill=color)


def _dashed_line(
    draw: ImageDraw.ImageDraw,
    start: tuple[float, float],
    end: tuple[float, float],
    color: tuple[int, int, int, int],
    width: int = 2,
) -> None:
    x1, y1 = start
    x2, y2 = end
    distance = max(abs(x2 - x1), abs(y2 - y1))
    steps = max(1, round(distance / 18))
    for index in range(0, steps, 2):
        start_ratio = index / steps
        end_ratio = min(1.0, (index + 1) / steps)
        draw.line(
            (
                x1 + (x2 - x1) * start_ratio,
                y1 + (y2 - y1) * start_ratio,
                x1 + (x2 - x1) * end_ratio,
                y1 + (y2 - y1) * end_ratio,
            ),
            fill=color,
            width=width,
        )


def _draw_output_regions(
    draw: ImageDraw.ImageDraw,
    regions: Mapping[str, tuple[int, int, int, int]],
) -> None:
    """Draw the main Photoshop UI region rectangles."""
    draw.rectangle(
        regions["output"],
        outline=DEBUG_INK,
        width=DEBUG_OUTPUT_BORDER_WIDTH,
    )
    for name, (color, width) in DEBUG_REGION_OUTLINES.items():
        draw.rectangle(regions[name], outline=color, width=width)


def _draw_dashed_safe_bounds(
    draw: ImageDraw.ImageDraw,
    document_safe: tuple[int, int, int, int],
) -> None:
    """Draw the dashed document-safe rectangle."""
    left, top, right, bottom = document_safe
    corners = ((left, top), (right, top), (right, bottom), (left, bottom))
    for index, start in enumerate(corners):
        _dashed_line(draw, start, corners[(index + 1) % 4], DEBUG_SAFE_AREA_LINE, 3)


def _draw_safe_grid_lines(
    draw: ImageDraw.ImageDraw,
    document_safe: tuple[int, int, int, int],
) -> None:
    """Draw the safe-area alignment grid."""
    safe_left, safe_top, safe_right, safe_bottom = document_safe
    for division in range(1, SAFE_GRID_DIVISIONS):
        fraction = division / SAFE_GRID_DIVISIONS
        x = safe_left + (safe_right - safe_left) * fraction
        y = safe_top + (safe_bottom - safe_top) * fraction
        _dashed_line(draw, (x, safe_top), (x, safe_bottom), DEBUG_SAFE_AREA_GRID, 2)
        _dashed_line(draw, (safe_left, y), (safe_right, y), DEBUG_SAFE_AREA_GRID, 2)


def _draw_center_lines(
    draw: ImageDraw.ImageDraw,
    document: tuple[int, int, int, int],
) -> None:
    """Draw center alignment crosshair inside the document viewport."""
    center_x = (document[0] + document[2]) / 2.0
    center_y = (document[1] + document[3]) / 2.0
    draw.line(
        (center_x, document[1], center_x, document[3]),
        fill=DEBUG_CENTER_CROSS,
        width=5,
    )
    draw.line(
        (document[0], center_y, document[2], center_y),
        fill=DEBUG_CENTER_CROSS,
        width=5,
    )


def _draw_region_labels(
    draw: ImageDraw.ImageDraw,
    regions: Mapping[str, tuple[int, int, int, int]],
) -> None:
    """Draw text labels for each Photoshop UI region."""
    for name, label, offset in _REGION_LABELS:
        color = (
            DEBUG_SAFE_AREA_LINE
            if name == "document_safe"
            else (DEBUG_REGION_OUTLINES[name][0])
        )
        _region_label(draw, regions[name], label, color, offset=offset)


def _draw_debug_info(
    draw: ImageDraw.ImageDraw,
    frame_index: int,
    fps: float,
) -> None:
    """Draw the frame-info debug overlay."""
    label = (
        f"DESIGN MOCKUP DEBUG | frame {frame_index} | "
        f"{frame_index / max(1.0, fps):.2f}s | safe-area grid"
    )
    draw.rounded_rectangle(
        (16, 16, 610, 56),
        radius=8,
        fill=DEBUG_PLATE_FILL,
        outline=DEBUG_INK_SOFT,
        width=2,
    )
    draw.text((26, 26), label, fill=DEBUG_INK)


def draw_safe_area_grid(
    image: Image.Image,
    regions: Mapping[str, tuple[int, int, int, int]],
    frame_index: int = 0,
    fps: float = FPS,
) -> None:
    """Draw safe areas and alignment grid from precomputed Photoshop UI geometry."""
    draw = ImageDraw.Draw(image, "RGBA")
    _draw_output_regions(draw, regions)
    _draw_dashed_safe_bounds(draw, regions["document_safe"])
    _draw_safe_grid_lines(draw, regions["document_safe"])
    _draw_center_lines(draw, regions["document_viewport"])
    _draw_region_labels(draw, regions)
    _draw_debug_info(draw, frame_index, fps)


def render_debug_contact_sheet(
    frames: Sequence[tuple[int, Image.Image]],
    thumb_size: tuple[int, int] = (216, 384),
    label_height: int = 34,
) -> Image.Image:
    """Combine keyframe snapshots into a horizontal contact sheet."""
    if not frames:
        return Image.new("RGB", (100, 100), DEBUG_SHEET_BACKDROP[:3])
    count = len(frames)
    sheet_width = thumb_size[0] * count
    sheet_height = thumb_size[1] + label_height
    sheet = Image.new("RGB", (sheet_width, sheet_height), DEBUG_SHEET_BACKDROP[:3])
    draw = ImageDraw.Draw(sheet)

    for index, (frame_index, image) in enumerate(frames):
        thumb = image.copy()
        thumb.thumbnail(thumb_size, Image.Resampling.LANCZOS)
        left = index * thumb_size[0] + (thumb_size[0] - thumb.width) // 2
        top = label_height + (thumb_size[1] - thumb.height) // 2
        sheet.paste(thumb, (left, top))
        draw.text(
            (index * thumb_size[0] + 8, 9),
            f"frame {frame_index}",
            fill=DEBUG_INK,
        )
    return sheet


__all__ = [
    "checkerboard",
    "draw_safe_area_grid",
    "infer_scene_bounds",
    "render_debug_contact_sheet",
]
