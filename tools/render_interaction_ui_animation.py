from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw
from psd_tools import PSDImage

from modules.compositor.src.capabilities_design_mockup import DesignMockupBuilder
from tools.render_full_assembly_no_camera import adaptive_safe_zone_transform
from modules.compositor.src.capabilities_interaction_ui import SceneInteractionOverlayBuilder
from modules.compositor.src.capabilities_photoshop_ui import photoshop_document_rect


DEFAULT_MANIFEST = Path("/tmp/.psd-timelapse-centered-work/scripting-manifest-sycan-front-shirt.json")
DEFAULT_PSD = Path("tests/fixtures/psd-sycan/sycan-front-shirt.psd")
DEFAULT_OUTPUT_DIR = Path("/tmp/interaction-ui-debug")
OUTPUT_SIZE = (1080, 1920)
CHECKER_TILE = 32


def load_psd_layers(psd_path: Path) -> dict[str, tuple[tuple[int, int, int, int], Image.Image]]:
    """Load independent PSD layer pixels and native bounds for cursor mapping."""
    psd = PSDImage.open(psd_path)
    layers: dict[str, tuple[tuple[int, int, int, int], Image.Image]] = {}
    for layer in psd:
        image = layer.composite()
        if image is None or layer.bbox is None:
            continue
        name = str(layer.name).split("\x00", 1)[0]
        layers[name] = (tuple(int(value) for value in layer.bbox), image.convert("RGBA"))
    return layers


def load_manifest(manifest_path: Path) -> tuple[list[dict[str, object]], dict[str, object], int, float]:
    """Load scripting and animator manifests for the complete frame range."""
    scripting = json.loads(manifest_path.read_text(encoding="utf-8"))
    animator_path = manifest_path.with_name(manifest_path.name.replace("scripting-manifest-", "animator-manifest-"))
    animator = json.loads(animator_path.read_text(encoding="utf-8"))
    layers = scripting.get("layers", [])
    animator_layers = animator.get("layers", {})
    if not isinstance(layers, list) or not isinstance(animator_layers, dict):
        raise ValueError("Interaction manifests have invalid layer structures")
    return layers, animator_layers, int(scripting.get("total_frames", 0)), float(scripting.get("fps", 30.0))


def checkerboard(size: tuple[int, int]) -> Image.Image:
    """Create a preview background without adding any Photoshop or artwork pixels."""
    image = Image.new("RGBA", size, (220, 220, 220, 255))
    draw = ImageDraw.Draw(image)
    for top in range(0, size[1], CHECKER_TILE):
        for left in range(0, size[0], CHECKER_TILE):
            if ((left // CHECKER_TILE) + (top // CHECKER_TILE)) % 2:
                draw.rectangle((left, top, left + CHECKER_TILE - 1, top + CHECKER_TILE - 1), fill=(185, 185, 185, 255))
    return image


def encode_preview(preview_dir: Path, output_path: Path, fps: float) -> None:
    """Encode checkerboard previews into a reviewable full-animation MP4."""
    command = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-framerate",
        str(fps),
        "-i",
        str(preview_dir / "frame-%06d.png"),
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output_path),
    ]
    subprocess.run(command, check=True)


def main() -> None:
    """Render the complete cursor/brush animation without Photoshop or artwork planes."""
    parser = argparse.ArgumentParser(description="Render full Interaction UI animation only")
    parser.add_argument("--psd", type=Path, default=DEFAULT_PSD)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    layer_images = load_psd_layers(args.psd)
    manifest_layers, animator_layers, total_frames, fps = load_manifest(args.manifest)
    scene_size, scene_origin = DesignMockupBuilder.infer_scene_space(layer_images)
    output_size = OUTPUT_SIZE
    document_rect = photoshop_document_rect(output_size)
    safe_transform = adaptive_safe_zone_transform(output_size, document_rect, layer_images, manifest_layers)
    transparent_dir = args.output_dir / "transparent_frames"
    preview_dir = args.output_dir / "preview_frames"
    transparent_dir.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)

    for frame_index in range(total_frames):
        transparent_path = SceneInteractionOverlayBuilder.write_overlay(
            output_size,
            document_rect,
            scene_size,
            scene_origin,
            layer_images,
            manifest_layers,
            animator_layers,
            frame_index,
            transparent_dir,
            screen_transform=safe_transform,
        )
        overlay = Image.open(transparent_path).convert("RGBA")
        preview = checkerboard(output_size)
        preview.alpha_composite(overlay)
        preview.save(preview_dir / f"frame-{frame_index:06d}.png")

    video_path = args.output_dir / "interaction-ui-full-animation.mp4"
    encode_preview(preview_dir, video_path, fps)
    metadata = {
        "output_size": output_size,
        "total_frames": total_frames,
        "fps": fps,
        "transparent_frames": str(transparent_dir),
        "preview_frames": str(preview_dir),
        "video": str(video_path),
        "plane": "Interaction UI only",
        "includes": ["cursor", "drag pointer", "brush ring"],
        "excludes": ["Photoshop UI", "Design Mockup", "Camera Projection"],
    }
    (args.output_dir / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
