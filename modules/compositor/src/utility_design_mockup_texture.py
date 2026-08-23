"""Stateless brush-reveal and silhouette-clipping texture rendering."""

from collections.abc import Mapping
from pathlib import Path

from PIL import Image

from modules.compositor.src.utility_frame_composer import (
    apply_brush_reveal,
    clip_brush_to_silhouette,
    manifest_brush_progress,
    manifest_clip_progress,
)
from modules.compositor.src.utility_technical_rendering import store_texture

_REVEAL_CACHE_LIMIT = 512

_REVEAL_CACHE: dict[tuple[str, float, float, tuple[int, int]], Image.Image] = {}

_BRUSH_ANIMATIONS = frozenset({"brush", "drag"})


def animation_type_of(manifest_layer: Mapping[str, object]) -> str:
    """Return the lowercase animation type declared by a manifest layer."""
    return str(manifest_layer.get("animation_type", "none")).lower()


def brush_progress(
    manifest_layer: Mapping[str, object],
    animator_layer: Mapping[str, object],
    frame_index: int,
) -> float:
    """Return brush reveal progress, or full progress for non-brush layers."""
    if animation_type_of(manifest_layer) != "brush":
        return 1.0
    return manifest_brush_progress(animator_layer, frame_index)


def clip_progress(
    manifest_layer: Mapping[str, object],
    frame_index: int,
    has_silhouette: bool,
) -> float:
    """Return silhouette clip progress for animated layers with a silhouette."""
    if animation_type_of(manifest_layer) in _BRUSH_ANIMATIONS and has_silhouette:
        return manifest_clip_progress(manifest_layer, frame_index)
    return 1.0


def render_layer_texture(
    layer_id: str,
    image: Image.Image,
    manifest_layer: Mapping[str, object],
    animator_layer: Mapping[str, object],
    frame_index: int,
    silhouette_layer: tuple[tuple[int, int, int, int], object] | None,
    destination: tuple[int, int],
    texture_dir: Path,
) -> Path:
    """Render and store the animated reveal texture for one layer frame."""
    progress = brush_progress(manifest_layer, animator_layer, frame_index)
    clipped = clip_progress(manifest_layer, frame_index, silhouette_layer is not None)
    cache_key = (layer_id, round(progress, 3), round(clipped, 3), destination)
    rendered = _REVEAL_CACHE.get(cache_key)
    if rendered is None:
        rendered = _apply_reveal_effects(
            image, manifest_layer, silhouette_layer, destination, progress, clipped
        )
        _cache_rendered_texture(cache_key, rendered)
    texture_path = texture_dir / f"{layer_id}-{frame_index:06d}.png"
    store_texture(str(texture_path), rendered)
    return texture_path


def _apply_reveal_effects(
    image: Image.Image,
    manifest_layer: Mapping[str, object],
    silhouette_layer: tuple[tuple[int, int, int, int], object] | None,
    destination: tuple[int, int],
    progress: float,
    clipped: float,
) -> Image.Image:
    """Apply directional brush reveal followed by silhouette clipping."""
    revealed = _brush_reveal(image.convert("RGBA"), manifest_layer, progress)
    return _silhouette_clip(
        revealed, manifest_layer, silhouette_layer, destination, clipped
    )


def _brush_reveal(
    image: Image.Image,
    manifest_layer: Mapping[str, object],
    progress: float,
) -> Image.Image:
    """Reveal the layer along its motion direction while it animates as a brush."""
    if animation_type_of(manifest_layer) != "brush":
        return image
    return apply_brush_reveal(
        image,
        progress,
        str(manifest_layer.get("motion", "vertical")),
        str(manifest_layer.get("source_direction", "top")),
        max(image.width, image.height) * 0.08,
    )


def _silhouette_clip(
    image: Image.Image,
    manifest_layer: Mapping[str, object],
    silhouette_layer: tuple[tuple[int, int, int, int], object] | None,
    destination: tuple[int, int],
    clipped: float,
) -> Image.Image:
    """Clip the revealed layer against the mockup silhouette during brush or drag."""
    if (
        animation_type_of(manifest_layer) not in _BRUSH_ANIMATIONS
        or silhouette_layer is None
    ):
        return image
    return clip_brush_to_silhouette(
        image,
        destination,
        silhouette_layer,
        clipped,
        str(manifest_layer.get("motion", "vertical")),
        str(manifest_layer.get("source_direction", "top")),
    )


def _cache_rendered_texture(
    cache_key: tuple[str, float, float, tuple[int, int]],
    rendered: Image.Image,
) -> None:
    """Store a rendered reveal texture in the bounded LRU cache."""
    if len(_REVEAL_CACHE) >= _REVEAL_CACHE_LIMIT:
        _REVEAL_CACHE.pop(next(iter(_REVEAL_CACHE)))
    _REVEAL_CACHE[cache_key] = rendered


__all__ = [
    "animation_type_of",
    "brush_progress",
    "clip_progress",
    "render_layer_texture",
]
