"""Stateless debug rendering, geometric inspection, and contact sheet utilities."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping
from modules.compositor.src.utility_frame_composer import load_psd_root_layers
from modules.compositor.src.utility_photoshop_ui import (
    photoshop_document_rect,
    photoshop_safe_area_geometry,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CanvasRect,
    SceneLayer,
)

TILE_SIZE = 32
SAFE_GRID_DIVISIONS = 4


def infer_scene_bounds(
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], Any]],
) -> tuple[tuple[int, int], tuple[int, int]]:
    """Compute combined bounding box and top-left origin across extracted layers."""
    if not layer_images:
        raise ValueError("Cannot infer scene space without extracted layers")
    bounds = [
        tuple(int(value) for value in data[0]) for data in layer_images.values()
    ]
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
) -> None:
    left, top = rect[0], rect[1]
    label_width = max(120, len(label) * 12 + 18)
    label_height = 28
    draw.rounded_rectangle(
        (left + 8, top + 8, left + 8 + label_width, top + 8 + label_height),
        radius=6,
        fill=(20, 20, 20, 220),
        outline=color,
        width=2,
    )
    draw.text((left + 17, top + 14), label, fill=color)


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


def draw_safe_area_grid(
    image: Image.Image,
    output_size: tuple[int, int] = (1080, 1920),
    frame_index: int = 0,
    fps: float = 30.0,
) -> None:
    """Draw safe areas and alignment grid derived from Photoshop UI geometry."""
    draw = ImageDraw.Draw(image, "RGBA")
    regions = photoshop_safe_area_geometry(output_size)
    output = regions["output"]
    header = regions["header"]
    workspace = regions["workspace"]
    left_toolbar = regions["left_toolbar"]
    right_toolbar = regions["right_toolbar"]
    document = regions["document_viewport"]
    document_safe = regions["document_safe"]
    layers_panel = regions["layers_panel"]

    draw.rectangle(output, outline=(255, 255, 255, 255), width=8)
    draw.rectangle(header, outline=(255, 110, 110, 255), width=4)
    draw.rectangle(workspace, outline=(90, 190, 255, 255), width=3)
    draw.rectangle(left_toolbar, outline=(70, 150, 255, 255), width=4)
    draw.rectangle(right_toolbar, outline=(170, 100, 255, 255), width=4)
    draw.rectangle(document, outline=(250, 190, 20, 255), width=6)
    draw.rectangle(layers_panel, outline=(180, 120, 255, 255), width=4)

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

    safe_left, safe_top, safe_right, safe_bottom = document_safe
    for division in range(1, SAFE_GRID_DIVISIONS):
        fraction = division / SAFE_GRID_DIVISIONS
        x = safe_left + (safe_right - safe_left) * fraction
        y = safe_top + (safe_bottom - safe_top) * fraction
        _dashed_line(draw, (x, safe_top), (x, safe_bottom), (40, 150, 220, 220), 2)
        _dashed_line(draw, (safe_left, y), (safe_right, y), (40, 150, 220, 220), 2)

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

    _region_label(draw, header, "HEADER SAFE AREA", (255, 110, 110, 255))
    _region_label(draw, left_toolbar, "LEFT TOOLBAR", (70, 150, 255, 255))
    _region_label(draw, right_toolbar, "RIGHT SIDEBAR", (170, 100, 255, 255))
    _region_label(draw, document, "DOCUMENT VIEWPORT", (250, 190, 20, 255))
    _region_label(draw, document_safe, "DESIGN SAFE AREA", (40, 220, 120, 255))
    _region_label(draw, layers_panel, "LAYERS PANEL / FOOTER", (180, 120, 255, 255))

    label = (
        f"DESIGN MOCKUP DEBUG | frame {frame_index} | "
        f"{frame_index / max(1.0, fps):.2f}s | safe-area grid"
    )
    draw.rounded_rectangle(
        (16, 16, 610, 60),
        radius=8,
        fill=(20, 20, 20, 230),
        outline=(255, 255, 255, 220),
        width=2,
    )
    draw.text((28, 28), label, fill=(255, 255, 255, 255))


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


def inspect_psd_scene_geometry(
    psd_path: Path,
    output_size: tuple[int, int] = (1080, 1920),
) -> dict[str, Any]:
    """Compute and structure complete scene space geometry metrics for one PSD."""
    layer_images = load_psd_root_layers(psd_path)
    scene_size, scene_origin = infer_scene_bounds(layer_images)
    doc_rect = photoshop_document_rect(output_size)
    mapping = CanvasMapping.from_scene_bounds(
        output_size,
        scene_size,
        scene_origin,
        document_rect=CanvasRect(*doc_rect),
    )
    layer_diagnostics: list[dict[str, Any]] = []
    for name, (bounds, raw_image) in layer_images.items():
        image = raw_image if isinstance(raw_image, Image.Image) else Image.new("RGBA", (1, 1))
        alpha_bbox = image.getchannel("A").getbbox()
        center_x = bounds[0] + (bounds[2] - bounds[0]) / 2.0
        center_y = bounds[1] + (bounds[3] - bounds[1]) / 2.0
        world_center = mapping.scene_to_world((center_x, center_y))
        layer_diagnostics.append(
            {
                "name": name,
                "source_bounds": bounds,
                "image_size": image.size,
                "alpha_bbox": alpha_bbox,
                "world_position": (
                    round(world_center.x, 3),
                    round(world_center.y, 3),
                    round(world_center.z, 3),
                ),
            }
        )

    return {
        "psd_path": str(psd_path),
        "output_size": output_size,
        "scene_size": scene_size,
        "scene_origin": scene_origin,
        "document_rect": doc_rect,
        "scene_fit_scale": round(mapping.scene_fit_scale, 5),
        "ui_scale": round(mapping.ui_scale, 5),
        "clip_bounds_world": [round(v, 3) for v in mapping.clip_bounds_world()],
        "layers_count": len(layer_images),
        "layers": layer_diagnostics,
    }


def render_mockup_debug_frame(
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], Any]],
    mapped_layers: Sequence[SceneLayer],
    frame_index: int,
    total_frames: int,
    output_size: tuple[int, int] = (1080, 1920),
    fps: float = 30.0,
) -> Image.Image:
    """Render one debug frame combining checkerboard, mockup planes, and safe grid."""
    output = checkerboard(output_size)
    scene_size, scene_origin = infer_scene_bounds(layer_images)
    doc_rect = photoshop_document_rect(output_size)
    mapping = CanvasMapping.from_scene_bounds(
        output_size,
        scene_size,
        scene_origin,
        document_rect=CanvasRect(*doc_rect),
    )
    scene_width, scene_height = scene_size
    for layer in mapped_layers:
        if not layer.visible:
            continue
        image: Image.Image
        if layer.image_data is not None and isinstance(layer.image_data, Image.Image):
            image = layer.image_data
        elif layer.texture_path:
            image = Image.open(layer.texture_path).convert("RGBA")
        else:
            continue
        position = layer.transform.position
        absolute_center = (
            scene_origin[0] + scene_width / 2.0 + position.x,
            scene_origin[1] + scene_height / 2.0 - position.y,
        )
        output_center = mapping.scene_to_output(absolute_center)
        target_size = (
            max(1, round(image.width * mapping.document_rect.width / scene_width)),
            max(1, round(image.height * mapping.document_rect.height / scene_height)),
        )
        resized = image.resize(target_size, Image.Resampling.LANCZOS)
        destination = (
            round(output_center[0] - resized.width / 2.0),
            round(output_center[1] - resized.height / 2.0),
        )
        output.alpha_composite(resized, dest=destination)
        ImageDraw.Draw(output).text(
            (destination[0] + 8, destination[1] + 8),
            layer.name,
            fill=(255, 255, 0, 255),
        )

    draw_safe_area_grid(output, output_size, frame_index=frame_index, fps=fps)
    return output

