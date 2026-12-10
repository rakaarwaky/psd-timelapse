"""Stateless PSD layer loading and silhouette discovery utility functions."""

from __future__ import annotations

import logging
import re
from collections.abc import Mapping, Sequence
from pathlib import Path

from PIL import Image
from psd_tools import PSDImage

from modules.compositor.src.taxonomy_compositor_constant import PSD_EXTRACTION_MAX_BYTES
from modules.compositor.src.taxonomy_compositor_error import PsdExtractionBudgetError
from modules.compositor.src.taxonomy_compositor_vo import (
    RootLayerRecord,
)
from modules.shared.src.taxonomy_logging_constant import LOGGER_NAME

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


def _generate_layer_id(layer: object, index: int, depth: int) -> str:
    """Return the same stable layer id the Scripting stage emits.

    The Scripting adapter keys its manifest layers on this exact token
    (``layer_<psd-layer-id>`` when the document carries a usable numeric id,
    else ``layer_<depth>_<index>``), so the extraction map and the manifest
    agree on one stable identifier that two identically-named layers in one
    document can never share.
    """
    layer_id = getattr(layer, "layer_id", None)
    if isinstance(layer_id, int) and layer_id >= 0:
        return f"layer_{layer_id}"
    return f"layer_{depth}_{index}"


def _clean_name(raw: object) -> str:
    """Return the null-stripped display name the Scripting stage sanitizes.

    Mirrors the Scripting ``sanitize_name`` rule (control characters removed,
    edge whitespace trimmed) so the display name an extraction carries is the
    one the manifest and the Layers-panel rows resolve.
    """
    return re.sub(r"[\x00-\x1f\x7f]", "", str(raw)).strip()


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


def write_fx_clip_sidecar(
    path: Path,
    clip_bbox: tuple[int, int, int, int],
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
) -> None:
    """Rasterize the FX clip sidecar: 255 inside the base layer's content box, 0 outside.

    The sidecar is sized to the union of every extracted layer's bounding
    box — the same extent the renderer's texture cache and the mask
    compositing path share — so the clip box and the layer rasters register
    in one coordinate space. The base layer's box may sit partially outside
    the union (an oversized background), in which case the intersection is
    used: pixels nobody rasterizes are never composited, so clipping them
    again would be a no-op.
    """
    lefts, tops, rights, bottoms = [], [], [], []
    for record in layer_images.values():
        bounds = record[0]
        lefts.append(int(bounds[0]))
        tops.append(int(bounds[1]))
        rights.append(int(bounds[2]))
        bottoms.append(int(bounds[3]))
    union_left, union_top = min(lefts), min(tops)
    union_right, union_bottom = max(rights), max(bottoms)
    clip_left, clip_top, clip_right, clip_bottom = (int(value) for value in clip_bbox)
    x0 = max(0, clip_left - union_left)
    y0 = max(0, clip_top - union_top)
    x1 = min(union_right - union_left, clip_right - union_left)
    y1 = min(union_bottom - union_top, clip_bottom - union_top)
    mask = Image.new("L", (union_right - union_left, union_bottom - union_top), 0)
    if x1 > x0 and y1 > y0:
        mask.paste(Image.new("L", (x1 - x0, y1 - y0), 255), (x0, y0))
    path.parent.mkdir(parents=True, exist_ok=True)
    mask.save(path)


def load_psd_root_layers(
    psd_path: Path,
    *,
    max_bytes: int = PSD_EXTRACTION_MAX_BYTES,
) -> dict[str, tuple[tuple[int, int, int, int], object]]:
    """Load every root-level layer, keyed on the stable Scripting ``layer_<id>``.

    Every visible root raster is decoded and retained simultaneously (plus an
    RGBA conversion), so scene memory scales with the sum of layer pixel
    areas — not the compressed file size. ``max_bytes`` bounds that sum: the
    running total is checked against each layer's bounding box BEFORE its
    pixels are composited (a document that cannot fit never pays the decode),
    and against the actual converted image sizes before retention (a bbox that
    undershot the real raster is caught too). Exceeding the budget raises
    ``PsdExtractionBudgetError`` with the layer and totals that tripped it.

    Each layer is extracted exactly once and identified by the same canonical
    ``layer_id`` the Scripting stage writes into its manifest, so two root
    layers that share a display name no longer alias to one set of pixels
    (review/3 BE-003). Hidden layers are kept and flagged so the compositor
    can skip their planes without failing scene preparation (review/3 BE-004).

    Every extracted layer is decoded and retained simultaneously (plus an RGBA
    conversion), so scene memory scales with the sum of layer pixel areas —
    not the compressed file size. ``max_bytes`` bounds that sum: the running
    total is checked against each layer's bounding box BEFORE its pixels are
    composited (a document that cannot fit never pays the decode), and against
    the actual converted image sizes before retention (a bbox that undershot
    the real raster is caught too). Exceeding the budget raises
    ``PsdExtractionBudgetError`` with the layer and totals that tripped it.
    """
    psd = PSDImage.open(psd_path)
    layers: dict[str, tuple[tuple[int, int, int, int], object]] = {}
    estimated_total = 0
    decoded_total = 0
    for index, layer in enumerate(psd):
        if not layer.is_visible():
            continue
        cleaned = _clean_name(layer.name)
        bbox = (layer.left, layer.top, layer.right, layer.bottom)
        is_visible = layer.is_visible()
        # Budget estimate check runs BEFORE composite: a visible layer that
        # cannot fit never pays the decode. Invisible layers cost nothing
        # toward the limit.
        if is_visible:
            width = max(0, bbox[2] - bbox[0])
            height = max(0, bbox[3] - bbox[1])
            estimated_total += width * height * 4
            if estimated_total > max_bytes:
                raise PsdExtractionBudgetError(
                    f"PSD {psd_path} exceeds the {max_bytes}-byte decoded-layer "
                    f"budget at visible root layer {cleaned!r} (~{estimated_total} "
                    f"bytes estimated across the layers scanned so far). Split "
                    "the document into fewer/smaller root layers or raise "
                    "PSD_EXTRACTION_MAX_BYTES."
                )
        image = _try_get_layer_image(layer)
        if image is None:
            # No pixels extracted; still emit a placeholder for hidden layers
            # so the stable layer_id sequence is preserved.
            layer_id = _generate_layer_id(layer, index, 0)
            layers[layer_id] = (
                bbox,
                RootLayerRecord(
                    layer_id=layer_id,
                    bbox=bbox,
                    image=Image.new("RGBA", (0, 0)),
                    is_visible=False,
                    display_name=cleaned,
                ),
            )
            continue

        layer_id = _generate_layer_id(layer, index, 0)
        rgba = image.convert("RGBA")

        if is_visible:
            decoded_total += rgba.width * rgba.height * 4
            if decoded_total > max_bytes:
                raise PsdExtractionBudgetError(
                    f"PSD {psd_path} exceeds the {max_bytes}-byte decoded-"
                    f"layer budget at visible root layer {cleaned!r} "
                    f"({decoded_total} decoded bytes retained so far, larger "
                    "than its bounding-box estimate). Split the document or "
                    "raise PSD_EXTRACTION_MAX_BYTES."
                )

        layers[layer_id] = (
            bbox,
            RootLayerRecord(
                layer_id=layer_id,
                bbox=bbox,
                image=rgba,
                is_visible=is_visible,
                display_name=cleaned,
            ),
        )
    return layers


def find_silhouette_layer(
    layer_images: Mapping[str, tuple[tuple[int, int, int, int], object]],
    manifest_layers: Sequence[Mapping[str, object]],
) -> tuple[tuple[int, int, int, int], object] | None:
    """Find the first visible static manifest layer that has a rendered image."""
    for layer in manifest_layers:
        if str(layer.get("animation_type", "none")).lower() != "none":
            continue
        if layer.get("visible", True) is False:
            continue
        layer_id = str(layer.get("id", ""))
        record = layer_images.get(layer_id)
        if record is None:
            continue
        # A hidden static layer must not act as the mockup silhouette source.
        payload = record[1]
        if isinstance(payload, RootLayerRecord) and not payload.is_visible:
            continue
        return record
    return None


__all__ = [
    "find_silhouette_layer",
    "load_psd_root_layers",
    "write_fx_clip_sidecar",
]
