from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image
from psd_tools import PSDImage

from modules.compositor.src.capabilities_photoshop_ui import compose_photoshop_ui_frame, photoshop_document_rect


DEFAULT_MANIFEST = Path("/tmp/.psd-timelapse-centered-work/scripting-manifest-sycan-front-shirt.json")
DEFAULT_PSD = Path("tests/fixtures/psd-sycan/sycan-front-shirt.psd")
DEFAULT_OUTPUT_SIZE = (1080, 1920)


def load_psd_layers(psd_path: Path) -> dict[str, tuple[tuple[int, int, int, int], Image.Image]]:
    """Load independent PSD layers for the Photoshop Layers panel thumbnails."""
    psd = PSDImage.open(psd_path)
    layers: dict[str, tuple[tuple[int, int, int, int], Image.Image]] = {}
    for layer in psd:
        image = layer.composite()
        if image is None or layer.bbox is None:
            continue
        name = str(layer.name).split("\x00", 1)[0]
        layers[name] = (tuple(int(value) for value in layer.bbox), image.convert("RGBA"))
    return layers


def load_manifest(manifest_path: Path) -> tuple[list[dict[str, object]], int]:
    """Load scripting metadata and total frame count."""
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    layers = manifest.get("layers", [])
    if not isinstance(layers, list):
        raise ValueError("Scripting manifest layers must be a list")
    total_frames = int(manifest.get("total_frames", 0))
    return layers, total_frames


def active_layer_id(layers: list[dict[str, object]], frame_index: int) -> str | None:
    """Return the active animation layer for one Photoshop UI frame."""
    for layer in reversed(layers):
        animation_type = str(layer.get("animation_type", "none")).lower()
        visible_range = layer.get("visible_range", [0, -1])
        if animation_type not in {"brush", "drag"} or not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
            continue
        if int(visible_range[0]) <= frame_index <= int(visible_range[1]):
            return str(layer.get("id", ""))
    return None


def parse_size(value: str) -> tuple[int, int]:
    """Parse WIDTHxHEIGHT output syntax."""
    try:
        width_text, height_text = value.lower().split("x", 1)
        width, height = int(width_text), int(height_text)
    except ValueError as error:
        raise argparse.ArgumentTypeError("Output size must use WIDTHxHEIGHT syntax") from error
    if width <= 0 or height <= 0:
        raise argparse.ArgumentTypeError("Output dimensions must be positive")
    return width, height


def main() -> None:
    """Render one Photoshop UI frame to a PNG file."""
    parser = argparse.ArgumentParser(description="Render one Photoshop UI frame only")
    parser.add_argument("--frame", type=int, default=0, help="Frame index to render")
    parser.add_argument("--psd", type=Path, default=DEFAULT_PSD)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output", type=Path, default=Path("/tmp/photoshop-ui-frame.png"))
    parser.add_argument("--size", type=parse_size, default=DEFAULT_OUTPUT_SIZE)
    args = parser.parse_args()
    if args.frame < 0:
        raise ValueError("Frame index must not be negative")

    layers, total_frames = load_manifest(args.manifest)
    if total_frames and args.frame >= total_frames:
        raise ValueError(f"Frame {args.frame} is outside manifest range 0..{total_frames - 1}")
    layer_images = load_psd_layers(args.psd)
    viewport = photoshop_document_rect(args.size)
    document = Image.new("RGBA", (max(1, viewport[2] - viewport[0]), max(1, viewport[3] - viewport[1])), (0, 0, 0, 0))
    output = compose_photoshop_ui_frame(
        document,
        args.size,
        layers=layers,
        layer_images=layer_images,
        frame_index=args.frame,
        active_layer_id=active_layer_id(layers, args.frame),
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.save(args.output)
    metadata = {
        "frame": args.frame,
        "output": str(args.output),
        "output_size": args.size,
        "document_viewport": viewport,
        "plane": "Photoshop UI only",
        "includes": ["header", "footer", "left_toolbar", "right_sidebar", "document_viewport", "layers_panel"],
        "excludes": ["Design Mockup", "cursor", "brush", "Camera Projection"],
    }
    args.output.with_suffix(".json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
