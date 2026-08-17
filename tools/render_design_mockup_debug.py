from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw
from psd_tools import PSDImage

from modules.compositor.src.capabilities_canvas_mapping import CanvasMapping
from modules.compositor.src.capabilities_design_mockup import DesignMockupBuilder
from modules.compositor.src.capabilities_photoshop_ui import photoshop_safe_area_geometry


OUTPUT_SIZE = (1080, 1920)
TILE_SIZE = 32
SAFE_GRID_DIVISIONS = 4


def load_psd_layers(psd_path: Path) -> dict[str, tuple[tuple[int, int, int, int], Image.Image]]:
    """Extract independent RGBA layers and native bounds from the fixture PSD."""
    psd = PSDImage.open(psd_path)
    layers: dict[str, tuple[tuple[int, int, int, int], Image.Image]] = {}
    for layer in psd:
        image = layer.composite()
        if image is None or layer.bbox is None:
            continue
        name = str(layer.name).split("\x00", 1)[0]
        layers[name] = (tuple(int(value) for value in layer.bbox), image.convert("RGBA"))
    return layers


def load_manifest(path: Path) -> tuple[list[dict[str, object]], dict[str, object], int, float]:
    """Load the actual scripting and animator manifests produced for the fixture."""
    scripting = json.loads(path.read_text(encoding="utf-8"))
    animator_path = path.with_name(path.name.replace("scripting-manifest-", "animator-manifest-"))
    animator = json.loads(animator_path.read_text(encoding="utf-8"))
    return scripting["layers"], animator["layers"], int(animator["total_frames"]), float(animator["fps"])


def checkerboard(size: tuple[int, int]) -> Image.Image:
    """Create an opaque checkerboard debug surface for transparent-alpha auditing."""
    image = Image.new("RGBA", size, (220, 220, 220, 255))
    draw = ImageDraw.Draw(image)
    for top in range(0, size[1], TILE_SIZE):
        for left in range(0, size[0], TILE_SIZE):
            if ((left // TILE_SIZE) + (top // TILE_SIZE)) % 2:
                draw.rectangle((left, top, left + TILE_SIZE - 1, top + TILE_SIZE - 1), fill=(185, 185, 185, 255))
    return image


def _region_label(draw: ImageDraw.ImageDraw, rect: tuple[int, int, int, int], label: str, color: tuple[int, int, int, int]) -> None:
    left, top, right, bottom = rect
    label_width = max(120, len(label) * 12 + 18)
    label_height = 28
    draw.rounded_rectangle((left + 8, top + 8, left + 8 + label_width, top + 8 + label_height), radius=6, fill=(20, 20, 20, 220), outline=color, width=2)
    draw.text((left + 17, top + 14), label, fill=color)


def _dashed_line(draw: ImageDraw.ImageDraw, start: tuple[float, float], end: tuple[float, float], color: tuple[int, int, int, int], width: int = 2) -> None:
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


def draw_grid(image: Image.Image, mapping: CanvasMapping, frame_index: int, fps: float) -> None:
    """Draw safe areas derived from the runtime Photoshop UI geometry."""
    draw = ImageDraw.Draw(image, "RGBA")
    regions = photoshop_safe_area_geometry(OUTPUT_SIZE)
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
    _dashed_line(draw, (document_safe[0], document_safe[1]), (document_safe[2], document_safe[1]), (40, 220, 120, 255), 3)
    _dashed_line(draw, (document_safe[2], document_safe[1]), (document_safe[2], document_safe[3]), (40, 220, 120, 255), 3)
    _dashed_line(draw, (document_safe[2], document_safe[3]), (document_safe[0], document_safe[3]), (40, 220, 120, 255), 3)
    _dashed_line(draw, (document_safe[0], document_safe[3]), (document_safe[0], document_safe[1]), (40, 220, 120, 255), 3)

    safe_left, safe_top, safe_right, safe_bottom = document_safe
    for division in range(1, SAFE_GRID_DIVISIONS):
        fraction = division / SAFE_GRID_DIVISIONS
        x = safe_left + (safe_right - safe_left) * fraction
        y = safe_top + (safe_bottom - safe_top) * fraction
        _dashed_line(draw, (x, safe_top), (x, safe_bottom), (40, 150, 220, 220), 2)
        _dashed_line(draw, (safe_left, y), (safe_right, y), (40, 150, 220, 220), 2)

    center_x = (document[0] + document[2]) / 2.0
    center_y = (document[1] + document[3]) / 2.0
    draw.line((center_x, document[1], center_x, document[3]), fill=(235, 35, 45, 255), width=5)
    draw.line((document[0], center_y, document[2], center_y), fill=(235, 35, 45, 255), width=5)
    _region_label(draw, header, "HEADER SAFE AREA", (255, 110, 110, 255))
    _region_label(draw, left_toolbar, "LEFT TOOLBAR", (70, 150, 255, 255))
    _region_label(draw, right_toolbar, "RIGHT SIDEBAR", (170, 100, 255, 255))
    _region_label(draw, document, "DOCUMENT VIEWPORT", (250, 190, 20, 255))
    _region_label(draw, document_safe, "DESIGN SAFE AREA", (40, 220, 120, 255))
    _region_label(draw, layers_panel, "LAYERS PANEL / FOOTER", (180, 120, 255, 255))
    label = f"DESIGN MOCKUP DEBUG  |  frame {frame_index}  |  {frame_index / fps:.2f}s  |  safe-area grid"
    draw.rounded_rectangle((16, 16, 610, 60), radius=8, fill=(20, 20, 20, 230), outline=(255, 255, 255, 220), width=2)
    draw.text((28, 28), label, fill=(255, 255, 255, 255))


def place_design_mockup(
    output: Image.Image,
    mapped_layers: tuple[object, ...],
    mapping: CanvasMapping,
    scene_size: tuple[int, int],
    scene_origin: tuple[int, int],
) -> None:
    """Place only Design Mockup planes into the mapped 9:16 debug viewport."""
    scene_width, scene_height = scene_size
    for layer in mapped_layers:
        if not layer.visible:
            continue
        image = Image.open(layer.texture_path).convert("RGBA")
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
        ImageDraw.Draw(output).text((destination[0] + 8, destination[1] + 8), layer.name, fill=(255, 255, 0, 255))


def main() -> None:
    """Render the complete Design Mockup debug animation as PNG frames."""
    root = Path("tests/fixtures/psd-sycan")
    psd_path = root / "sycan-front-shirt.psd"
    manifest_path = Path("/tmp/.psd-timelapse-centered-work/scripting-manifest-sycan-front-shirt.json")
    output_dir = Path("/tmp/design-mockup-debug")
    frames_dir = output_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    layer_images = load_psd_layers(psd_path)
    manifest_layers, animator_layers, total_frames, fps = load_manifest(manifest_path)
    scene_size, scene_origin = DesignMockupBuilder.infer_scene_space(layer_images)
    mapping = CanvasMapping.from_scene_bounds(OUTPUT_SIZE, scene_size, scene_origin)
    base_layers = DesignMockupBuilder.map_layers(
        layer_images,
        manifest_layers,
        scene_size,
        output_dir / "textures",
        scene_origin,
    )

    for frame_index in range(total_frames):
        mapped_layers = DesignMockupBuilder.map_frame_with_reveals(
            base_layers,
            layer_images,
            manifest_layers,
            animator_layers,
            frame_index,
            scene_size,
            output_dir / "textures",
            scene_origin,
        )
        frame = checkerboard(OUTPUT_SIZE)
        place_design_mockup(frame, mapped_layers, mapping, scene_size, scene_origin)
        draw_grid(frame, mapping, frame_index, fps)
        frame.save(frames_dir / f"frame-{frame_index:04d}.png")

    metadata = {
        "output_size": OUTPUT_SIZE,
        "total_frames": total_frames,
        "fps": fps,
        "scene_size": scene_size,
        "scene_origin": scene_origin,
        "document_rect": mapping.document_rect.__dict__,
        "photoshop_safe_area": photoshop_safe_area_geometry(OUTPUT_SIZE),
        "frames_dir": str(frames_dir),
    }
    (output_dir / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
