"""Stateless debug rendering primitives for checkerboards and safe-area grids."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from PIL import Image, ImageDraw

from modules.shared.src.compositor.taxonomy_compositor_constant import (
    SAFE_GRID_DIVISIONS,
    TILE_SIZE,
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
    image = Image.new("RGBA", size, (220, 220, 220, 255))
    draw = ImageDraw.Draw(image)
    for top in range(0, size[1], tile_size):
        for left in range(0, size[0], tile_size):
            if ((left // tile_size) + (top // tile_size)) % 2:
                draw.rectangle(
                    (left, top, left + tile_size - 1, top + tile_size - 1),
                    fill=(185, 185, 185, 255),
                )
    return image


def _region_label(
    draw: ImageDraw.ImageDraw,
    rect: tuple[int, int, int, int],
    label: str,
    color: tuple[int, int, int, int],
    offset: tuple[int, int] = (8, 8),
) -> None:
    left, top = rect[0] + offset[0], rect[1] + offset[1]
    label_width = max(120, len(label) * 11 + 22)
    label_height = 28
    draw.rounded_rectangle(
        (left, top, left + label_width, top + label_height),
        radius=6,
        fill=(20, 20, 20, 230),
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
    output = regions["output"]
    header = regions["header"]
    workspace = regions["workspace"]
    left_toolbar = regions["left_toolbar"]
    right_toolbar = regions["right_toolbar"]
    document = regions["document_viewport"]
    layers_panel = regions["layers_panel"]
    draw.rectangle(output, outline=(255, 255, 255, 255), width=8)
    draw.rectangle(header, outline=(255, 110, 110, 255), width=4)
    draw.rectangle(workspace, outline=(90, 190, 255, 255), width=3)
    draw.rectangle(left_toolbar, outline=(70, 150, 255, 255), width=4)
    draw.rectangle(right_toolbar, outline=(170, 100, 255, 255), width=4)
    draw.rectangle(document, outline=(250, 190, 20, 255), width=6)
    draw.rectangle(layers_panel, outline=(180, 120, 255, 255), width=4)


def _draw_dashed_safe_bounds(
    draw: ImageDraw.ImageDraw,
    document_safe: tuple[int, int, int, int],
) -> None:
    """Draw the dashed document-safe rectangle."""
    _dashed_line(
        draw,
        (document_safe[0], document_safe[1]),
        (document_safe[2], document_safe[1]),
        (40, 220, 120, 255),
        3,
    )
    _dashed_line(
        draw,
        (document_safe[2], document_safe[1]),
        (document_safe[2], document_safe[3]),
        (40, 220, 120, 255),
        3,
    )
    _dashed_line(
        draw,
        (document_safe[2], document_safe[3]),
        (document_safe[0], document_safe[3]),
        (40, 220, 120, 255),
        3,
    )
    _dashed_line(
        draw,
        (document_safe[0], document_safe[3]),
        (document_safe[0], document_safe[1]),
        (40, 220, 120, 255),
        3,
    )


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
        _dashed_line(draw, (x, safe_top), (x, safe_bottom), (40, 150, 220, 220), 2)
        _dashed_line(draw, (safe_left, y), (safe_right, y), (40, 150, 220, 220), 2)


def _draw_center_lines(
    draw: ImageDraw.ImageDraw,
    document: tuple[int, int, int, int],
) -> None:
    """Draw center alignment crosshair inside the document viewport."""
    center_x = (document[0] + document[2]) / 2.0
    center_y = (document[1] + document[3]) / 2.0
    draw.line(
        (center_x, document[1], center_x, document[3]),
        fill=(235, 35, 45, 255),
        width=5,
    )
    draw.line(
        (document[0], center_y, document[2], center_y),
        fill=(235, 35, 45, 255),
        width=5,
    )


def _draw_region_labels(
    draw: ImageDraw.ImageDraw,
    regions: Mapping[str, tuple[int, int, int, int]],
) -> None:
    """Draw text labels for each Photoshop UI region."""
    header = regions["header"]
    left_toolbar = regions["left_toolbar"]
    right_toolbar = regions["right_toolbar"]
    document = regions["document_viewport"]
    document_safe = regions["document_safe"]
    layers_panel = regions["layers_panel"]
    _region_label(draw, header, "HEADER SAFE AREA", (255, 110, 110, 255), offset=(8, 70))
    _region_label(draw, left_toolbar, "LEFT TOOLBAR", (70, 150, 255, 255), offset=(8, 20))
    _region_label(draw, right_toolbar, "RIGHT SIDEBAR", (170, 100, 255, 255), offset=(8, 20))
    _region_label(draw, document, "DOCUMENT VIEWPORT", (250, 190, 20, 255), offset=(10, 10))
    _region_label(draw, document_safe, "DESIGN SAFE AREA", (40, 220, 120, 255), offset=(10, 48))
    _region_label(draw, layers_panel, "LAYERS PANEL / FOOTER", (180, 120, 255, 255), offset=(8, 8))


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
        fill=(20, 20, 20, 230),
        outline=(255, 255, 255, 220),
        width=2,
    )
    draw.text((26, 26), label, fill=(255, 255, 255, 255))


def draw_safe_area_grid(
    image: Image.Image,
    regions: Mapping[str, tuple[int, int, int, int]],
    frame_index: int = 0,
    fps: float = 30.0,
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
        return Image.new("RGB", (100, 100), "#111111")
    count = len(frames)
    sheet_width = thumb_size[0] * count
    sheet_height = thumb_size[1] + label_height
    sheet = Image.new("RGB", (sheet_width, sheet_height), "#111111")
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
            fill="white",
        )
    return sheet


__all__ = [
    "checkerboard",
    "draw_safe_area_grid",
    "infer_scene_bounds",
    "render_debug_contact_sheet",
]
