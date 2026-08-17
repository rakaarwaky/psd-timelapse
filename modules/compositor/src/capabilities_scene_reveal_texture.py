"""Build per-frame RGBA textures for brush reveal and clipping wipe."""

from collections.abc import Mapping
from pathlib import Path

from PIL import Image

from modules.compositor.src.capabilities_frame_composer import FrameComposer


class SceneRevealTextureBuilder:
    """Reuse the canonical reveal semantics as per-frame scene textures."""

    @staticmethod
    def write_layer_texture(
        layer_id: str,
        image: Image.Image,
        manifest_layer: Mapping[str, object],
        animator_layer: Mapping[str, object],
        frame_index: int,
        silhouette_layer: tuple[tuple[int, int, int, int], object] | None,
        destination: tuple[int, int],
        texture_dir: Path,
    ) -> Path:
        animation_type = str(manifest_layer.get("animation_type", "none")).lower()
        rendered = image.convert("RGBA")
        if animation_type == "brush":
            progress = FrameComposer._manifest_brush_progress(animator_layer, frame_index)
            rendered = FrameComposer._apply_brush_reveal(
                rendered,
                progress,
                str(manifest_layer.get("motion", "vertical")),
                str(manifest_layer.get("source_direction", "top")),
                max(rendered.width, rendered.height) * 0.08,
            )
        if animation_type in {"brush", "drag"} and silhouette_layer is not None:
            clip_progress = FrameComposer._manifest_clip_progress(manifest_layer, frame_index)
            rendered = FrameComposer._clip_brush_to_silhouette(
                rendered,
                destination,
                silhouette_layer,
                clip_progress,
                str(manifest_layer.get("motion", "vertical")),
                str(manifest_layer.get("source_direction", "top")),
            )
        texture_dir.mkdir(parents=True, exist_ok=True)
        texture_path = texture_dir / f"{layer_id}-{frame_index:06d}.png"
        rendered.save(texture_path)
        return texture_path


__all__ = ["SceneRevealTextureBuilder"]
