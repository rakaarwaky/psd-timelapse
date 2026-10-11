"""Stateless geometry utility functions for PSD layer processing."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

import numpy as np

from modules.shared.src.scripting.taxonomy_scripting_constant import (
    MAX_LAYER_RASTER_PIXELS,
)

if TYPE_CHECKING:
    from psd_tools.api.layers import Layer


def sanitize_name(raw: object) -> str:
    """Strip export artifacts: control characters and edge whitespace.

    Preserves meaningful content (case, unicode, inner spaces); removes
    only non-printable padding such as the trailing null bytes emitted
    by some PSD export tools.
    """
    name = str(raw) if raw else ""
    return re.sub(r"[\x00-\x1f\x7f]", "", name).strip()


def extract_bbox(
    bbox: tuple[int, int, int, int] | None,
) -> tuple[int, int, int, int]:
    """Convert a PSD bounding box into left, top, width, and height."""
    if bbox is None:
        return 0, 0, 0, 0
    left, top, right, bottom = bbox
    return left, top, max(0, right - left), max(0, bottom - top)


def layer_alpha(layer: Layer) -> np.ndarray | None:
    """Return the layer's 8-bit alpha mask without a full RGBA composite.

    psd-tools `topil()` rasterizes the layer (including its mask) far
    cheaper than `composite()`, which flattens the entire layer stack.
    Only the alpha channel is needed for content bounds and orientation.

    A bounding box that would rasterize more than MAX_LAYER_RASTER_PIXELS
    pixels is skipped (returns None) to cap the memory a single pathologically
    large layer can pull into the process; the caller degrades to the
    axis-aligned bbox instead.
    """
    bbox = layer.bbox
    if bbox is not None:
        _, _, right, bottom = bbox
        left, top = bbox[0], bbox[1]
        if (right - left) * (bottom - top) > MAX_LAYER_RASTER_PIXELS:
            return None
    try:
        image = layer.topil()
    except (AttributeError, IndexError, TypeError, ValueError):
        return None
    if image is None:
        return None
    return np.asarray(image.convert("RGBA"))[:, :, 3]


def tight_content_bbox(
    layer: Layer, alpha: np.ndarray | None = None
) -> tuple[int, int, int, int]:
    """Return the non-transparent content bounds in document coordinates."""
    try:
        if alpha is None:
            alpha = layer_alpha(layer)
        if alpha is None:
            return 0, 0, 0, 0
        rows = np.nonzero(np.count_nonzero(alpha, axis=1) > 0)[0]
        cols = np.nonzero(np.count_nonzero(alpha, axis=0) > 0)[0]
        if rows.size == 0 or cols.size == 0 or layer.bbox is None:
            return 0, 0, 0, 0
        base_left, base_top = layer.bbox[0], layer.bbox[1]
        left, top = int(cols.min()), int(rows.min())
        right, bottom = int(cols.max()) + 1, int(rows.max()) + 1
        return base_left + left, base_top + top, right - left, bottom - top
    except (AttributeError, IndexError, TypeError, ValueError):
        return 0, 0, 0, 0


def oriented_extent(
    layer: Layer, alpha: np.ndarray | None = None
) -> tuple[float, float, float]:
    """Return major extent, minor extent, and angle for inked pixels."""
    try:
        if alpha is None:
            alpha = layer_alpha(layer)
        if alpha is None:
            return 0.0, 0.0, 0.0
        ys, xs = np.nonzero(alpha > 0)
        if xs.size < 2:
            return 0.0, 0.0, 0.0
        points = np.column_stack([xs, ys]).astype(float)
        covariance = np.cov(points.T)
        _, vectors = np.linalg.eigh(covariance)
        projected = points @ vectors
        major = float(projected[:, 1].max() - projected[:, 1].min())
        minor = float(projected[:, 0].max() - projected[:, 0].min())
        angle = float(np.degrees(np.arctan2(vectors[1, 1], vectors[0, 1])) % 180)
        if minor > major:
            major, minor = minor, major
        return major, minor, angle
    except (AttributeError, IndexError, TypeError, ValueError):
        return 0.0, 0.0, 0.0


__all__ = [
    "extract_bbox",
    "layer_alpha",
    "oriented_extent",
    "sanitize_name",
    "tight_content_bbox",
]
