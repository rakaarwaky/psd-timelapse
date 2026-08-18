import argparse
import json
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw
from psd_tools import PSDImage

from modules.compositor.src.capabilities_design_mockup import DesignMockupBuilder
from modules.compositor.src.capabilities_interaction_ui import SceneInteractionOverlayBuilder
from modules.compositor.src.capabilities_photoshop_ui import (
    photoshop_document_rect,
    photoshop_safe_area_geometry,
    prepare_photoshop_ui_shell,
)


DEFAULT_PSD = Path("tests/fixtures/psd-sycan/sycan-front-shirt.psd")
DEFAULT_MANIFEST = Path("/tmp/.psd-timelapse-centered-work/scripting-manifest-sycan-front-shirt.json")
DEFAULT_OUTPUT_DIR = Path("/tmp/full-assembly-no-camera")
OUTPUT_SIZE = (1080, 1920)


def load_psd_layers(psd_path: Path) -> dict[str, tuple[tuple[int, int, int, int], Image.Image]]:
    """Load independent PSD pixels and native bounds for the runner."""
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
    """Load scripting and animator manifests for the runner."""
    scripting = json.loads(path.read_text(encoding="utf-8"))
    animator_path = path.with_name(path.name.replace("scripting-manifest-", "animator-manifest-"))
    animator = json.loads(animator_path.read_text(encoding="utf-8"))
    layers = scripting.get("layers", [])
    animator_layers = animator.get("layers", {})
    if not isinstance(layers, list) or not isinstance(animator_layers, dict):
        raise ValueError("Assembly manifests have invalid layer structures")
    return (
        layers,
        animator_layers,
        int(animator.get("total_frames", scripting.get("total_frames", 0))),
        float(animator.get("fps", scripting.get("fps", 30.0))),
    )


def encode_video(frames_dir: Path, output_path: Path, fps: float) -> None:
    """Encode runner-produced frames in order."""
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
    """Run the canonical capabilities as a no-camera assembly debug runner."""
    parser = argparse.ArgumentParser(description="Render full screen-space assembly without 3D camera")
    parser.add_argument("--psd", type=Path, default=DEFAULT_PSD)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    args = parser.parse_args()

    layer_images = load_psd_layers(args.psd)
    manifest_layers, animator_layers, total_frames, fps = load_manifests(args.manifest)
    scene_size, scene_origin = DesignMockupBuilder.infer_scene_space(layer_images)
    document_rect = photoshop_document_rect(OUTPUT_SIZE)
    geometry = photoshop_safe_area_geometry(OUTPUT_SIZE)
    safe_transform = DesignMockupBuilder.adaptive_safe_zone_transform(
        OUTPUT_SIZE,
        document_rect,
        layer_images,
        manifest_layers,
        tuple(float(value) for value in geometry["document_safe"]),
        tuple(float(value) for value in geometry["document_viewport"]),
    )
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
        DesignMockupBuilder.composite_screen_space(
            frame,
            frame_layers,
            scene_size,
            scene_origin,
            safe_transform,
        )
        frame.alpha_composite(
            prepare_photoshop_ui_shell(
                manifest_layers,
                layer_images,
                frame_index,
                OUTPUT_SIZE,
                document_rect,
                total_frames,
            )
        )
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
            screen_transform=safe_transform,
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
