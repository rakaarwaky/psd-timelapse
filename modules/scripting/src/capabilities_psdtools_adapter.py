"""PSD reader capability for the active Scripting main stream."""

from __future__ import annotations

import importlib.util
import logging
import os
from collections import OrderedDict
from collections.abc import Iterable, Sized
from typing import TYPE_CHECKING, Any, cast

if TYPE_CHECKING:
    import numpy as np
    from psd_tools.api.layers import Layer

from modules.scripting.src.contract_psd_reader_protocol import IPsdInputProtocol
from modules.scripting.src.taxonomy_scripting_error import (
    PsdParseError,
    PsdValidationError,
)
from modules.scripting.src.taxonomy_scripting_vo import (
    LayerId,
    LayerVO,
    PsdInfoVO,
    PsdLayerDataVO,
    ZLayer,
)
from modules.scripting.src.utility_scripting_geometry import (
    extract_bbox,
    layer_alpha,
    oriented_extent,
    sanitize_name,
    tight_content_bbox,
)
from modules.shared.src.taxonomy_common_vo import BlendMode, Bounds, Opacity
from modules.shared.src.taxonomy_logging_constant import LOGGER_NAME
from modules.shared.src.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.utility_common_layer_name import is_fx_layer


def psd_tools_available() -> bool:
    """Return whether the optional psd-tools dependency is installed."""
    return importlib.util.find_spec("psd_tools") is not None


# psd-tools 4-byte PSD blend-mode tag -> shared BlendMode.value (lowercase).
# The PSD spec pads 4-byte keys with a trailing space ("mul " not "mul").
# Covers the shared BlendMode members a real PSD can carry; every other tag
# (DISSOLVE, SOFT_LIGHT, HARD_LIGHT, ...) falls through to "normal".
_BLEND_KEY_TO_SHARED: dict[str, str] = {
    "norm": "normal",
    "mul ": "multiply",
    "idiv": "color_burn",
    "scrn": "screen",
    "over": "overlay",
}


def _blend_mode_key(bm: object) -> str:
    """Return the shared ``BlendMode.value`` for a psd-tools ``BlendMode``.

    psd-tools models the 4-byte PSD tag as the *value* of its bytes-backed
    ``BlendMode`` enum (e.g. ``BlendMode.NORMAL.value == b"norm"``); there is
    no ``.key`` attribute. The tag decodes to one of the table keys above, or
    to an unknown key that degrades to ``"normal"`` with a warning.
    """
    raw = getattr(bm, "value", None)
    if not isinstance(raw, (bytes, bytearray)):
        return "normal"
    key = raw.decode("latin-1")
    if key in _BLEND_KEY_TO_SHARED:
        return _BLEND_KEY_TO_SHARED[key]
    # A real PSD tag the table does not cover (DISSOLVE, SOFT_LIGHT, ...):
    # degrade to normal but log it, naming the raw tag, so unmapped modes are
    # not silent.
    logging.getLogger(LOGGER_NAME).warning(
        "blend tag %r not in table, defaulting to normal", key
    )
    return "normal"


# ─── Block 1: Module Declaration ───
class CapabilitiesPsdToolsAdapter(IPsdInputProtocol):
    """Read PSD metadata and ordered top-level visual layers."""

    #: Parsed documents live and die with the adapter that opened them (ARCH S2).
    _PSD_OBJECT_CACHE_MAX_SIZE = 16

    def __init__(self) -> None:
        self._psd_objects: OrderedDict[tuple[str, float], Any] = OrderedDict()
        self._psd_object_cache_max_size = self._PSD_OBJECT_CACHE_MAX_SIZE

    # ─── Block 2: Module Contract ───
    def validate_psd(self, file_path: PsdFilePathVO | str) -> None:
        """Validate one PSD input and raise an actionable error on failure."""
        path = self._resolve_path_str(file_path)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"PSD file not found: {path}")
        if not path.lower().endswith(".psd"):
            raise PsdValidationError(
                f"Unsupported file extension. Only .psd is supported: {path}"
            )
        if not psd_tools_available():
            raise RuntimeError("psd-tools dependency is not installed.")
        try:
            if self._cached_open_psd(path) is None:
                raise PsdParseError(f"Invalid or corrupt PSD input: {path}")
        except (FileNotFoundError, RuntimeError, ValueError, PsdValidationError):
            raise
        except Exception as error:
            raise PsdParseError(f"Invalid or corrupt PSD input: {path}") from error

    def get_psd_info(self, file_path: PsdFilePathVO | str) -> PsdInfoVO:
        """Return canvas dimensions and total layer count for one PSD."""
        path = self._resolve_path_str(file_path)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"PSD file not found: {path}")
        psd = self._cached_open_psd(path)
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
            self._layer_vo_for_dto(dto, index, len(top_level))
            for index, dto in enumerate(top_level)
        ]

    # ─── Block 3: Module Helpers ───
    def _layer_vo_for_dto(
        self, dto: PsdLayerDataVO, index: int, num_layers: int
    ) -> LayerVO:
        """Assemble one LayerVO from a parsed DTO, degrading bad blend keys."""
        try:
            blend_mode = BlendMode(dto.blend_mode_key)
        except ValueError:
            # A future table typo must degrade at load time, not raise.
            blend_mode = BlendMode.NORMAL
        return LayerVO(
            layer_id=LayerId(dto.layer_id),
            name=dto.name,
            z_layer=self._z_layer_for_index(index, num_layers),
            bounds=Bounds(
                x=float(dto.content_left),
                y=float(dto.content_top),
                width=float(dto.content_width),
                height=float(dto.content_height),
                angle_degrees=float(dto.oriented_angle),
            ),
            opacity=Opacity(dto.opacity / 255.0),
            is_visible=dto.is_visible,
            blend_mode=blend_mode,
            mask_texture_path=dto.mask_texture_path,
        )

    def _cached_open_psd(self, file_path: str) -> Any:
        """Open one PSD at most once per (path, mtime) for this adapter.

        A fresh adapter starts with an empty cache, so no run can be served a
        document another run parsed, and the cap bounds one instance only.
        """
        from psd_tools import PSDImage

        mtime = os.path.getmtime(file_path) if os.path.exists(file_path) else 0.0
        key = (file_path, mtime)
        cached = self._psd_objects.get(key)
        if cached is not None:
            return cached
        try:
            psd = PSDImage.open(file_path)
        except FileNotFoundError:
            raise
        except Exception as error:
            raise PsdParseError(f"Invalid or corrupt PSD input: {file_path}") from error

        self._psd_objects[key] = psd
        while len(self._psd_objects) > self._psd_object_cache_max_size:
            self._psd_objects.popitem(last=False)
        return psd

    @staticmethod
    def _resolve_path_str(file_path: object) -> str:
        """Normalize a value object or string into a filesystem path."""
        return str(getattr(file_path, "value", file_path))

    @staticmethod
    def _z_layer_for_index(idx: int, num_layers: int) -> ZLayer:
        """Map psd-tools document order to the compositor's visual z-order."""
        if num_layers == 1:
            # The only layer is the bottom layer, and the bottom layer is the
            # background (owner ruling 2026-09-15). Previously ZLayer.MIDDLE,
            # which let a one-layer PSD be classified as a draggable brush.
            return ZLayer.BOTTOM
        if idx == 0:
            return ZLayer.BOTTOM
        if idx == num_layers - 1:
            return ZLayer.TOPMOST
        return ZLayer.MIDDLE

    def _load_psd(self, file_path: str) -> list[PsdLayerDataVO]:
        """Parse one PSD into internal layer records used by the active path."""
        if not os.path.isfile(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")
        try:
            psd = self._cached_open_psd(file_path)
            dtos: list[PsdLayerDataVO] = []
            self._process_layers(psd, dtos, parent_id=None, depth=0)
            return dtos
        except (FileNotFoundError, PsdParseError, PsdValidationError):
            raise
        except Exception as error:
            raise PsdParseError(f"Invalid or corrupt PSD input: {file_path}") from error

    def _process_layers(
        self,
        parent_node: Iterable[Any],
        dtos: list[PsdLayerDataVO],
        parent_id: str | None,
        depth: int,
    ) -> None:
        """Extract geometry and hierarchy metadata for PSD layers."""
        total = len(cast(Sized, parent_node)) if hasattr(parent_node, "__len__") else -1
        logger = logging.getLogger(LOGGER_NAME)
        for index, layer in enumerate(parent_node):
            logger.debug("Parsed layer %d/%d: %s", index, total, layer.name)
            layer_id = self._generate_layer_id(layer, index, depth)
            left, top, width, height = self._extract_bbox(layer.bbox)
            if width == 0 or height == 0:
                raise PsdValidationError(
                    f"Layer '{layer.name or layer_id}' has no usable bounds "
                    f"(bbox={layer.bbox!r}); cannot continue."
                )
            # Rasterize the alpha channel ONCE and share it between both
            # geometry passes (was: topil() up to twice per layer).
            alpha = self._layer_alpha(layer)
            content_left, content_top, content_width, content_height = (
                self._tight_content_bbox(layer, alpha)
            )
            if content_width == 0 or content_height == 0:
                content_left, content_top, content_width, content_height = (
                    left,
                    top,
                    width,
                    height,
                )
            oriented_major, oriented_minor, oriented_angle = self._oriented_extent(
                layer, alpha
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
                blend_mode_key=_blend_mode_key(getattr(layer, "blend_mode", None)),
                parent_id=parent_id,
                is_group=bool(layer.is_group()),
                metadata={"depth": depth},
                mask_texture_path=self._mask_texture_path(layer, layer_id),
            )
            dtos.append(dto)
            # The active pipeline consumes top-level layers only; descending
            # into groups rasterized geometry that load_psd_for_input discards.

    @staticmethod
    def _mask_texture_path(layer: Layer, layer_id: str) -> str | None:
        """Return the sidecar mask filename when an FX layer carries a real mask.

        Plan §10.3 gates mask reads to FX layers only; the actual PNG write
        belongs to the texture-rasterization step that owns ``texture_dir``
        (PR3 resolves the marker against ``scene_tex_dir``).
        """
        name = sanitize_name(getattr(layer, "name", ""))
        if not is_fx_layer(name or f"Layer_{layer_id}"):
            return None
        mask = getattr(layer, "mask", None)
        if mask is None:
            return None
        # psd-tools Mask.has_real is a method (Mask.has_real() -> bool); a
        # stand-in modeling the mirror slip exposes it as a property. Read it
        # as a bool either way; missing or a property resolving to False both
        # mean "no real mask".
        has_real = getattr(mask, "has_real", None)
        if has_real is None:
            return None
        if callable(has_real):
            has_real = has_real()
        if not has_real:
            return None
        if mask.disabled:
            return None
        return f"{layer_id}-mask.png"

    @staticmethod
    def _generate_layer_id(layer: object, index: int, depth: int) -> str:
        """Return a stable PSD layer identifier."""
        layer_id = getattr(layer, "layer_id", None)
        if isinstance(layer_id, int) and layer_id >= 0:
            return f"layer_{layer_id}"
        return f"layer_{depth}_{index}"

    @staticmethod
    def _sanitize_name(raw: object) -> str:
        return sanitize_name(raw)

    @staticmethod
    def _extract_bbox(
        bbox: tuple[int, int, int, int] | None,
    ) -> tuple[int, int, int, int]:
        return extract_bbox(bbox)

    @staticmethod
    def _layer_alpha(layer: Layer) -> np.ndarray | None:
        return layer_alpha(layer)

    @staticmethod
    def _tight_content_bbox(
        layer: Layer, alpha: np.ndarray | None = None
    ) -> tuple[int, int, int, int]:
        return tight_content_bbox(layer, alpha=alpha)

    @staticmethod
    def _oriented_extent(
        layer: Layer, alpha: np.ndarray | None = None
    ) -> tuple[float, float, float]:
        return oriented_extent(layer, alpha=alpha)


__all__ = ["CapabilitiesPsdToolsAdapter"]
