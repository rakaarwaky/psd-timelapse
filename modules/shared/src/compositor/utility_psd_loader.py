"""Stateless PSD layer loading and silhouette discovery utility functions."""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from pathlib import Path

from PIL import Image
from psd_tools import PSDImage

from modules.shared.src.common.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.compositor.taxonomy_compositor_vo import clean_layer_name

_LOGGER = logging.getLogger(LOGGER_NAME)


def _composite_group_fallback(group: object) -> Image.Image | None:
    """Manually alpha composite visible child layers of a group if aggdraw/composite fails."""
    bbox = getattr(group, "bbox", None)
    if not bbox:
        return None
    w, h = int(bbox[2] - bbox[0]), int(bbox[3] - bbox[1])
    if w <= 0 or h <= 0:
        return None
    group_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    descendants = getattr(group, "descendants", None)
    if not callable(descendants):
        return group_img
    for sub in descendants():
        if getattr(sub, "is_group", lambda: False)():
            continue
        if not getattr(sub, "visible", True):
            continue
        sub_img = None
        try:
            sub_img = sub.composite()
        except (OSError, RuntimeError, TypeError, ValueError, ImportError):
            if hasattr(sub, "topil"):
                try:
                    sub_img = sub.topil()
                except (OSError, RuntimeError, TypeError, ValueError, ImportError):
                    sub_img = None
        if sub_img is None:
            sub_name = getattr(sub, "name", "<unknown>")
            _LOGGER.warning(
                "PSD sub-layer %r failed to composite; skipped in group fallback",
                sub_name,
            )
            continue
        if sub_img is not None:
            sub_rgba = sub_img.convert("RGBA")
            sub_left = getattr(sub, "left", bbox[0])
            sub_top = getattr(sub, "top", bbox[1])
            offset_x = int(sub_left - bbox[0])
            offset_y = int(sub_top - bbox[1])
            if (
                offset_x >= 0
                and offset_y >= 0
                and offset_x + sub_rgba.width <= w
                and offset_y + sub_rgba.height <= h
            ):
                group_img.alpha_composite(sub_rgba, (offset_x, offset_y))
            else:
                group_img.paste(sub_rgba, (offset_x, offset_y), sub_rgba)
    return group_img


def _try_get_layer_image(layer: object) -> Image.Image | None:
    """Return a composite image for a PSD layer, falling back to topil()."""
    try:
        image = getattr(layer, "composite", lambda: None)()
    except (ImportError, OSError, RuntimeError, ValueError):
        image = None
    if image is None and hasattr(layer, "topil"):
        try:
            image = getattr(layer, "topil", lambda: None)()
        except (ImportError, OSError, RuntimeError, ValueError):
            image = None
    if image is None and getattr(layer, "is_group", lambda: False)():
        image = _composite_group_fallback(layer)
    if image is None:
        layer_name = getattr(layer, "name", "<unknown>")
        _LOGGER.warning(
            "PSD layer %r produced no image after composite and topil fallbacks",
            layer_name,
        )
    return image


def load_psd_root_layers(
    psd_path: Path,
) -> dict[str, tuple[tuple[int, int, int, int], object]]:
    """Load visible root-level layers from a PSD file."""
    psd = PSDImage.open(psd_path)
    layers: dict[str, tuple[tuple[int, int, int, int], object]] = {}
    for layer in psd:
        if not layer.is_visible():
            continue
        cleaned = clean_layer_name(layer.name)
        bbox = (layer.left, layer.top, layer.right, layer.bottom)
        image = _try_get_layer_image(layer)
        if image is not None:
            layers[cleaned] = (bbox, image.convert("RGBA"))
    return layers


def find_silhouette_layer(
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    manifest_layers: Sequence[Mapping[str, object]],
) -> tuple[tuple[int, int, int, int], object] | None:
    """Find the first static manifest layer that has a rendered image."""
    for layer in manifest_layers:
        if str(layer.get("animation_type", "none")).lower() != "none":
            continue
        name = clean_layer_name(layer.get("name", ""))
        if name in layer_images:
            return layer_images[name]
    return None


__all__ = [
    "find_silhouette_layer",
    "load_psd_root_layers",
]
