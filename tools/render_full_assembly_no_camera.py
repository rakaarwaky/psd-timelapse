from __future__ import annotations

import argparse
import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw
from psd_tools import PSDImage

from modules.compositor.src.capabilities_design_mockup import DesignMockupBuilder
from modules.compositor.src.capabilities_interaction_ui import SceneInteractionOverlayBuilder
from modules.compositor.src.capabilities_photoshop_ui import (
    compose_photoshop_ui_frame,
    photoshop_document_rect,
    photoshop_safe_area_geometry,
)


DEFAULT_PSD = Path("tests/fixtures/psd-sycan/sycan-front-shirt.psd")
DEFAULT_MANIFEST = Path("/tmp/.psd-timelapse-centered-work/scripting-manifest-sycan-front-shirt.json")
DEFAULT_OUTPUT_DIR = Path("/tmp/full-assembly-no-camera")
OUTPUT_SIZE = (1080, 1920)


def load_psd_layers(psd_path: Path) -> dict[str, tuple[tuple[int, int, int, int], Image.Image]]:
    """Load independent PSD pixels and native bounds."""
    psd = PSDImage.open(psd_path)
    layers: dict[str, tuple[tuple[int, int, int, int], Image.Image]] = {}
    for layer in psd:
        image = layer.composite()
        if image is None or layer.bbox is None:
            continue
        name = str(layer.name).split("\x00", 1)[0]
        layers[name] = (tuple(int(value) for value in layer.bbox), image.convert("RGBA"))
    return layers


def load_manifests(path: Path) -> tuple[list[dict[str, object]], dict[str, object], int, float]:
    """Load scripting and animator manifests for the complete frame range."""
    scripting = json.loads(path.read_text(encoding="utf-8"))
    animator_path = path.with_name(path.name.replace("scripting-manifest-", "animator-manifest-"))
    animator = json.loads(animator_path.read_text(encoding="utf-8"))
    layers = scripting.get("layers", [])
    animator_layers = animator.get("layers", {})
    if not isinstance(layers, list) or not isinstance(animator_layers, dict):
        raise ValueError("Assembly manifests have invalid layer structures")
    return layers, animator_layers, int(animator.get("total_frames", scripting.get("total_frames", 0))), float(animator.get("fps", scripting.get("fps", 30.0)))


def held_ui_manifest(layers: list[dict[str, object]], total_frames: int) -> list[dict[str, object]]:
    """Make Photoshop layer visibility match completed Design Mockup hold behavior."""
    held: list[dict[str, object]] = []
    for layer in layers:
        copy = dict(layer)
        if copy.get("hold_after_animation", True) is True:
            visible_range = copy.get("visible_range", [0, total_frames - 1])
            if isinstance(visible_range, (list, tuple)) and len(visible_range) == 2:
                copy["visible_range"] = [int(visible_range[0]), max(total_frames - 1, int(visible_range[1]))]
        held.append(copy)
    return held


def active_layer_id(layers: list[dict[str, object]], frame_index: int) -> str | None:
    """Return the topmost active action for the Layers panel."""
    active: str | None = None
    for layer in layers:
        animation_type = str(layer.get("animation_type", "none")).lower()
        visible_range = layer.get("visible_range", [0, -1])
        if animation_type not in {"brush", "drag"} or not isinstance(visible_range, (list, tuple)) or len(visible_range) != 2:
            continue
        if int(visible_range[0]) <= frame_index <= int(visible_range[1]):
            active = str(layer.get("id", "")) or active
    return active


@dataclass(frozen=True)
class SafeZoneTransform:
    """Screen-space transform that keeps the mockup silhouette inside a safe area."""

    source_bounds: tuple[float, float, float, float]
    source_center: tuple[float, float]
    target_center: tuple[float, float]
    pixels_per_scene: float
    safe_rect: tuple[float, float, float, float]


def adaptive_safe_zone_transform(
    output_size: tuple[int, int],
    document_rect: tuple[int, int, int, int],
    layer_images: dict[str, tuple[tuple[int, int, int, int], Image.Image]],
    manifest_layers: list[dict[str, object]],
) -> SafeZoneTransform:
    """Fit the actual hoodie alpha silhouette inside an inset Photoshop safe area."""
    if not manifest_layers:
        raise ValueError("Cannot calculate Design Mockup safe zone without manifest layers")
    mockup_manifest = next(
        (item for item in manifest_layers if str(item.get("animation_type", "none")).lower() == "none"),
        manifest_layers[0],
    )
    mockup_name = str(mockup_manifest.get("name", "")).split("\\x00", 1)[0]
    layer_data = layer_images.get(mockup_name)
    if layer_data is None:
        raise ValueError(f"Mockup layer {mockup_name!r} is missing from PSD")
    native_bounds, image = layer_data
    alpha_bbox = image.getchannel("A").getbbox()
    if alpha_bbox is None:
        raise ValueError(f"Mockup layer {mockup_name!r} has no visible alpha pixels")
    alpha_left, alpha_top, alpha_right, alpha_bottom = alpha_bbox
    source_bounds = (
        native_bounds[0] + alpha_left,
        native_bounds[1] + alpha_top,
        native_bounds[0] + alpha_right,
        native_bounds[1] + alpha_bottom,
    )
    source_width = source_bounds[2] - source_bounds[0]
    source_height = source_bounds[3] - source_bounds[1]
    geometry = photoshop_safe_area_geometry(output_size)
    if tuple(document_rect) != geometry["document_viewport"]:
        raise ValueError("Design Mockup placement must use the Photoshop runtime document viewport")
    document_safe = geometry["document_safe"]
    extra_margin = max(24, round(output_size[0] * 0.04))
    safe_rect = (
        document_safe[0] + extra_margin,
        document_safe[1] + extra_margin,
        document_safe[2] - extra_margin,
        document_safe[3] - extra_margin,
    )
    safe_width = safe_rect[2] - safe_rect[0]
    safe_height = safe_rect[3] - safe_rect[1]
    if safe_width <= 0 or safe_height <= 0:
        raise ValueError("Photoshop Design Mockup safe area is not large enough")
    pixels_per_scene = min(safe_width / source_width, safe_height / source_height) * 0.92
    return SafeZoneTransform(
        source_bounds=tuple(float(value) for value in source_bounds),
        source_center=((source_bounds[0] + source_bounds[2]) / 2.0, (source_bounds[1] + source_bounds[3]) / 2.0),
        target_center=((safe_rect[0] + safe_rect[2]) / 2.0, (safe_rect[1] + safe_rect[3]) / 2.0),
        pixels_per_scene=pixels_per_scene,
        safe_rect=safe_rect,
    )


def composite_design_mockup(
    output: Image.Image,
    layers: tuple[object, ...],
    scene_size: tuple[int, int],
    scene_origin: tuple[int, int],
    safe_transform: SafeZoneTransform,
) -> None:
    """Composite Design Mockup using one silhouette-aware screen-space transform."""
    scene_width, scene_height = scene_size
    for layer in layers:
        if not layer.visible or layer.opacity <= 0.0:
            continue
        texture = Image.open(layer.texture_path).convert("RGBA")
        position = layer.transform.position
        # DesignMockupBuilder stores positions around the extracted scene center in Cartesian-up coordinates.
        scene_center = (
            scene_origin[0] + scene_width / 2.0 + position.x,
            scene_origin[1] + scene_height / 2.0 - position.y,
        )
        screen_center = (
            safe_transform.target_center[0] + (scene_center[0] - safe_transform.source_center[0]) * safe_transform.pixels_per_scene,
            safe_transform.target_center[1] + (scene_center[1] - safe_transform.source_center[1]) * safe_transform.pixels_per_scene,
        )
        target_size = (
            max(1, round(texture.width * safe_transform.pixels_per_scene)),
            max(1, round(texture.height * safe_transform.pixels_per_scene)),
        )
        resized = texture.resize(target_size, Image.Resampling.LANCZOS)
        if layer.opacity < 1.0:
            alpha = resized.getchannel("A").point(lambda value: round(value * layer.opacity))
            resized.putalpha(alpha)
        output.alpha_composite(
            resized,
            dest=(round(screen_center[0] - resized.width / 2.0), round(screen_center[1] - resized.height / 2.0)),
        )


def prepare_ui_shell(
    layers: list[dict[str, object]],
    layer_images: dict[str, tuple[tuple[int, int, int, int], Image.Image]],
    frame_index: int,
    output_size: tuple[int, int],
    document_rect: tuple[int, int, int, int],
    total_frames: int,
) -> Image.Image:
    """Render Photoshop chrome with a transparent document viewport."""
    shell = compose_photoshop_ui_frame(
        Image.new("RGBA", output_size, (0, 0, 0, 0)),
        output_size,
        layers=held_ui_manifest(layers, total_frames),
        layer_images=layer_images,
        frame_index=frame_index,
        active_layer_id=active_layer_id(layers, frame_index),
    )
    alpha = shell.getchannel("A")
    ImageDraw.Draw(alpha).rectangle(document_rect, fill=0)
    shell.putalpha(alpha)
    return shell


def encode_video(frames_dir: Path, output_path: Path, fps: float) -> None:
    """Encode screen-space assembly frames in order."""
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-framerate",
            str(fps),
            "-i",
            str(frames_dir / "frame-%06d.png"),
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
        ],
        check=True,
    )


def main() -> None:
    """Render all frames of the full assembly without Camera Projection."""
    parser = argparse.ArgumentParser(description="Render full screen-space assembly without 3D camera")
    parser.add_argument("--psd", type=Path, default=DEFAULT_PSD)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    layer_images = load_psd_layers(args.psd)
    manifest_layers, animator_layers, total_frames, fps = load_manifests(args.manifest)
    scene_size, scene_origin = DesignMockupBuilder.infer_scene_space(layer_images)
    document_rect = photoshop_document_rect(OUTPUT_SIZE)
    safe_transform = adaptive_safe_zone_transform(OUTPUT_SIZE, document_rect, layer_images, manifest_layers)
    base_layers = DesignMockupBuilder.map_layers(
        layer_images,
        manifest_layers,
        scene_size,
        args.output_dir / "design-textures",
        scene_origin,
    )
    frames_dir = args.output_dir / "frames"
    textures_dir = args.output_dir / "frame-textures"
    frames_dir.mkdir(parents=True, exist_ok=True)
    textures_dir.mkdir(parents=True, exist_ok=True)

    for frame_index in range(total_frames):
        frame_layers = DesignMockupBuilder.map_frame_with_reveals(
            base_layers,
            layer_images,
            manifest_layers,
            animator_layers,
            frame_index,
            scene_size,
            textures_dir,
            scene_origin,
        )
        frame = Image.new("RGBA", OUTPUT_SIZE, (0, 0, 0, 0))
        canvas = Image.new("RGBA", OUTPUT_SIZE, (0, 0, 0, 0))
        ImageDraw.Draw(canvas).rectangle(document_rect, fill=(83, 83, 83, 255))
        frame.alpha_composite(canvas)
        composite_design_mockup(frame, frame_layers, scene_size, scene_origin, safe_transform)
        frame.alpha_composite(prepare_ui_shell(layers=manifest_layers, layer_images=layer_images, frame_index=frame_index, output_size=OUTPUT_SIZE, document_rect=document_rect, total_frames=total_frames))
        interaction_path = SceneInteractionOverlayBuilder.write_overlay(
            OUTPUT_SIZE,
            document_rect,
            scene_size,
            scene_origin,
            layer_images,
            manifest_layers,
            animator_layers,
            frame_index,
            args.output_dir / "interaction-textures",
        )
        frame.alpha_composite(Image.open(interaction_path).convert("RGBA"))
        frame.save(frames_dir / f"frame-{frame_index:06d}.png")

    video_path = args.output_dir / "full-assembly-no-camera.mp4"
    encode_video(frames_dir, video_path, fps)
    metadata = {
        "output_size": OUTPUT_SIZE,
        "total_frames": total_frames,
        "fps": fps,
        "document_rect": document_rect,
        "video": str(video_path),
        "frames_dir": str(frames_dir),
        "camera_projection": False,
        "layers": ["Photoshop UI", "Design Mockup", "Interaction UI"],
        "design_mockup_safe_zone": {
            "safe_rect": [round(value, 2) for value in safe_transform.safe_rect],
            "source_alpha_bounds": [round(value, 2) for value in safe_transform.source_bounds],
            "source_center": [round(value, 2) for value in safe_transform.source_center],
            "target_center": [round(value, 2) for value in safe_transform.target_center],
            "pixels_per_scene": round(safe_transform.pixels_per_scene, 6),
            "fit_factor": 0.92,
        },
    }
    (args.output_dir / "metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
