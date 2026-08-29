"""PSD reader capability for the active Scripting main stream."""

from __future__ import annotations

import os
import re
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

import numpy as np

if TYPE_CHECKING:
    from psd_tools.api.layers import Layer

from modules.scripting.src.utility_scripting_psdtools_helpers import psd_tools_available
from modules.shared.src.common.taxonomy_common_vo import Bounds, Opacity
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.scripting.contract_psd_reader_protocol import PsdInputProtocol
from modules.shared.src.scripting.taxonomy_scripting_error import PsdParseError
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerId,
    LayerVO,
    PsdInfoVO,
    PsdLayerDataVO,
    ZLayer,
)

_PSD_OBJECT_CACHE: dict[tuple[str, float], Any] = {}
_PSD_OBJECT_CACHE_MAX_SIZE: int = 16


def _cached_open_psd(file_path: str) -> Any:
    from psd_tools import PSDImage

    mtime = os.path.getmtime(file_path) if os.path.exists(file_path) else 0.0
    key = (file_path, mtime)
    if key in _PSD_OBJECT_CACHE:
        return _PSD_OBJECT_CACHE[key]
    try:
        psd = PSDImage.open(file_path)
    except (FileNotFoundError, RuntimeError):
        raise
    except Exception as error:
        raise PsdParseError(f"Invalid or corrupt PSD input: {file_path}") from error

    if len(_PSD_OBJECT_CACHE) >= _PSD_OBJECT_CACHE_MAX_SIZE:
        oldest_key = next(iter(_PSD_OBJECT_CACHE))
        _PSD_OBJECT_CACHE.pop(oldest_key, None)

    _PSD_OBJECT_CACHE[key] = psd
    return psd


class AdapterPsdTools(PsdInputProtocol):
    """Read PSD metadata and ordered top-level visual layers."""

    # ─── Block 1: Class Definition & Constructor ──────────────

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def validate_psd(self, file_path: PsdFilePathVO | str) -> None:
        """Validate one PSD input and raise an actionable error on failure."""
        path = self._resolve_path_str(file_path)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"PSD file not found: {path}")
        if not path.lower().endswith(".psd"):
            raise ValueError(
                f"Unsupported file extension. Only .psd is supported: {path}"
            )
        if not psd_tools_available():
            raise RuntimeError("psd-tools dependency is not installed.")
        try:
            if _cached_open_psd(path) is None:
                raise PsdParseError(f"Invalid or corrupt PSD input: {path}")
        except (FileNotFoundError, RuntimeError, ValueError):
            raise
        except Exception as error:
            raise PsdParseError(f"Invalid or corrupt PSD input: {path}") from error

    def get_psd_info(self, file_path: PsdFilePathVO | str) -> PsdInfoVO:
        """Return canvas dimensions and total layer count for one PSD."""
        path = self._resolve_path_str(file_path)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"PSD file not found: {path}")
        psd = _cached_open_psd(path)
        top_level = list(psd)
        layer_count = len(list(psd.descendants()))
        return PsdInfoVO(
            has_layers=layer_count > 0,
            width=int(psd.width),
            height=int(psd.height),
            layer_count=layer_count,
            top_level_count=len(top_level),
        )

    def load_psd_for_input(self, file_path: PsdFilePathVO | str) -> list[LayerVO]:
        """Load the ordered top-level PSD layers for Scripting."""
        dtos = self._load_psd(self._resolve_path_str(file_path))
        top_level = [dto for dto in dtos if dto.parent_id is None]
        return [
            LayerVO(
                layer_id=LayerId(dto.layer_id),
                name=dto.name,
                z_layer=self._z_layer_for_index(index, len(top_level)),
                bounds=Bounds(
                    x=float(dto.content_left),
                    y=float(dto.content_top),
                    width=float(dto.content_width),
                    height=float(dto.content_height),
                    angle_degrees=float(dto.oriented_angle),
                ),
                opacity=Opacity(dto.opacity / 255.0),
                is_visible=dto.is_visible,
            )
            for index, dto in enumerate(top_level)
        ]

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    @staticmethod
    def _resolve_path_str(file_path: object) -> str:
        """Normalize a value object or string into a filesystem path."""
        return str(getattr(file_path, "value", file_path))

    @staticmethod
    def _z_layer_for_index(idx: int, num_layers: int) -> ZLayer:
        """Map psd-tools document order to the compositor's visual z-order."""
        if num_layers == 1:
            return ZLayer.MIDDLE
        if idx == 0:
            return ZLayer.BOTTOM
        if idx == num_layers - 1:
            return ZLayer.TOPMOST
        return ZLayer.MIDDLE

    def _load_psd(self, file_path: str) -> list[PsdLayerDataVO]:
        """Parse one PSD into internal layer records used by the active path."""
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")
        psd = _cached_open_psd(file_path)
        dtos: list[PsdLayerDataVO] = []
        self._process_layers(psd, dtos, parent_id=None, depth=0)
        return dtos

    def _process_layers(
        self,
        parent_node: Iterable[Any],
        dtos: list[PsdLayerDataVO],
        parent_id: str | None,
        depth: int,
    ) -> None:
        """Extract geometry and hierarchy metadata for PSD layers."""
        for index, layer in enumerate(parent_node):
            layer_id = self._generate_layer_id(layer, index, depth)
            left, top, width, height = self._extract_bbox(layer.bbox)
            if width == 0 or height == 0:
                raise ValueError(
                    f"Layer '{layer.name or layer_id}' has no usable bounds "
                    f"(bbox={layer.bbox!r}); cannot continue."
                )
            content_left, content_top, content_width, content_height = (
                self._tight_content_bbox(layer)
            )
            if content_width == 0 or content_height == 0:
                content_left, content_top, content_width, content_height = (
                    left,
                    top,
                    width,
                    height,
                )
            oriented_major, oriented_minor, oriented_angle = self._oriented_extent(
                layer
            )
            if oriented_major == 0 or oriented_minor == 0:
                oriented_major, oriented_minor, oriented_angle = (
                    float(content_width),
                    float(content_height),
                    0.0,
                )

            dto = PsdLayerDataVO(
                name=self._sanitize_name(layer.name) or f"Layer_{layer_id}",
                layer_id=layer_id,
                is_visible=bool(layer.visible),
                left=left,
                top=top,
                width=width,
                height=height,
                content_left=content_left,
                content_top=content_top,
                content_width=content_width,
                content_height=content_height,
                oriented_major=oriented_major,
                oriented_minor=oriented_minor,
                oriented_angle=oriented_angle,
                opacity=int(layer.opacity),
                blend_mode_key="norm",
                parent_id=parent_id,
                is_group=bool(layer.is_group()),
                metadata={"depth": depth},
            )
            dtos.append(dto)
            if layer.is_group():
                self._process_layers(layer, dtos, parent_id=layer_id, depth=depth + 1)

    @staticmethod
    def _generate_layer_id(layer: object, index: int, depth: int) -> str:
        """Return a stable PSD layer identifier."""
        layer_id = getattr(layer, "layer_id", None)
        if isinstance(layer_id, int) and layer_id >= 0:
            return f"layer_{layer_id}"
        return f"layer_{depth}_{index}"

    @staticmethod
    def _sanitize_name(raw: object) -> str:
        """Strip export artifacts: control characters and edge whitespace.

        Preserves meaningful content (case, unicode, inner spaces); removes
        only non-printable padding such as the trailing null bytes emitted
        by some PSD export tools.
        """
        name = str(raw) if raw else ""
        return re.sub(r"[\x00-\x1f\x7f]", "", name).strip()

    @staticmethod
    def _extract_bbox(
        bbox: tuple[int, int, int, int] | None,
    ) -> tuple[int, int, int, int]:
        """Convert a PSD bounding box into left, top, width, and height."""
        if bbox is None:
            return 0, 0, 0, 0
        left, top, right, bottom = bbox
        return left, top, max(0, right - left), max(0, bottom - top)

    @staticmethod
    def _layer_alpha(layer: Layer) -> np.ndarray | None:
        """Return the layer's 8-bit alpha mask without a full RGBA composite.

        psd-tools `topil()` rasterizes the layer (including its mask) far
        cheaper than `composite()`, which flattens the entire layer stack.
        Only the alpha channel is needed for content bounds and orientation.
        """
        try:
            image = layer.topil()
        except (AttributeError, IndexError, TypeError, ValueError):
            return None
        if image is None:
            return None
        return np.asarray(image.convert("RGBA"))[:, :, 3]

    @staticmethod
    def _tight_content_bbox(layer: Layer) -> tuple[int, int, int, int]:
        """Return the non-transparent content bounds in document coordinates."""
        try:
            alpha = AdapterPsdTools._layer_alpha(layer)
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
        except AttributeError, IndexError, TypeError, ValueError:
            return 0, 0, 0, 0

    @staticmethod
    def _oriented_extent(layer: Layer) -> tuple[float, float, float]:
        """Return major extent, minor extent, and angle for inked pixels."""
        try:
            alpha = AdapterPsdTools._layer_alpha(layer)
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
        except AttributeError, IndexError, TypeError, ValueError:
            return 0.0, 0.0, 0.0
