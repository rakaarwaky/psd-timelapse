"""
Purpose: Implementasi PsdInputPort menggunakan library psd-tools untuk parsing file PSD.
"""

import importlib.util
import os
from collections.abc import Iterable, Iterator
from typing import Dict, List, Optional, Protocol, Tuple
from uuid import uuid4

import numpy as np

from modules.shared.src.scripting.contract_psd_reader_protocol import (
    PsdInputPort,
    PsdReaderPort as _port_reader,
)
from modules.shared.src.scripting.taxonomy_scripting_layer_vo import PsdLayerDataVO
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    BlendModeKeyVO,
    PsdFilePathVO,
    PsdInfoVO,
    LayerNameVO,
    RevealStyleVO,
)
from modules.shared.src.scripting.taxonomy_scripting_document_entity import LayerEntity
from modules.shared.src.scripting.taxonomy_scripting_document_vo import (
    IdentityMetadata,
    PersistentIdentity,
    Timestamp,
    Uuid,
)
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.common.taxonomy_common_vo import Bounds, BlendMode, LayerId
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName
from modules.shared.src.common.taxonomy_base_vo import ZLayer


class PsdImageProtocol(Protocol):
    mode: str

    def convert(self, mode: str) -> "PsdImageProtocol": ...


class PsdLayerProtocol(Protocol):
    layer_id: int | str | None
    name: str
    bbox: Tuple[int, int, int, int] | None
    opacity: int
    visible: bool
    blend_mode: object

    def composite(self, apply_effects: bool = True) -> PsdImageProtocol | None: ...

    def is_group(self) -> bool: ...

    def __iter__(self) -> Iterator["PsdLayerProtocol"]: ...


class PsdDocumentProtocol(Protocol):
    width: int
    height: int
    color_mode: int
    channels: int
    depth: int

    def descendants(self) -> Iterable[PsdLayerProtocol]: ...


BLEND_MODE_MAP = {
    "norm": BlendMode.NORMAL,
    "pass": BlendMode.NORMAL,
    "dark": BlendMode.DARKEN,
    "mul ": BlendMode.MULTIPLY,
    "idiv": BlendMode.COLOR_BURN,
    "lbrn": BlendMode.COLOR_BURN,
    "lite": BlendMode.LIGHTEN,
    "scrn": BlendMode.SCREEN,
    "div ": BlendMode.COLOR_DODGE,
    "lddg": BlendMode.COLOR_DODGE,
    "add ": BlendMode.SCREEN,
    "over": BlendMode.OVERLAY,
    "sLit": BlendMode.SOFT_LIGHT,
    "hLit": BlendMode.HARD_LIGHT,
    "vLit": BlendMode.SOFT_LIGHT,
    "lLit": BlendMode.SOFT_LIGHT,
    "pLit": BlendMode.HARD_LIGHT,
    "hMix": BlendMode.HARD_LIGHT,
    "diff": BlendMode.DIFFERENCE,
    "smud": BlendMode.EXCLUSION,
    "fsub": BlendMode.DIFFERENCE,
    "fdiv": BlendMode.DIFFERENCE,
    "hue ": BlendMode.Hue,
    "sat ": BlendMode.SATURATION,
    "colr": BlendMode.COLOR,
    "lum ": BlendMode.LUMINOSITY,
}


class AdapterPsdTools(_port_reader, PsdInputPort):
    """
    Adapter for reading PSD files using the psd-tools library.

    Provides comprehensive PSD parsing including:
    - Layer tree extraction with hierarchy
    - Blend mode translation to domain enum
    - Image rasterization to numpy arrays
    - Metadata extraction (DPI, color mode, etc.)
    """

    @staticmethod
    def _resolve_path_str(file_path: object) -> str:
        if hasattr(file_path, "value"):
            return str(file_path.value)
        return str(file_path)

    @staticmethod
    def _z_layer_for_index(idx: int, num_layers: int) -> "ZLayer":
        """Map a psd-tools document-order index to a visual ZLayer.

        psd-tools yields layers top-to-bottom in document order: index 0 is the
        BOTTOM layer visually, and the last index is the TOPMOST layer. This is the
        reverse of the visual z-order, so the endpoints are reversed here.
        """
        if num_layers == 1:
            return ZLayer.MIDDLE
        if idx == num_layers - 1:
            return ZLayer.TOPMOST
        if idx == 0:
            return ZLayer.BOTTOM
        return ZLayer.MIDDLE

    def __init__(self):
        self._psd_cache: Dict[str, PsdDocumentProtocol] = {}

    def validate_psd(self, file_path: PsdFilePathVO | str) -> bool:
        file_path = AdapterPsdTools._resolve_path_str(file_path)
        if not os.path.exists(file_path):
            return False
        if not file_path.lower().endswith((".psd", ".psb", ".pdd")):
            return False
        if not PsdToolsUtility.psd_tools_available():
            return False
        try:
            from psd_tools import PSDImage
            psd = PSDImage.open(file_path)
            return psd is not None
        except Exception:
            return False

    def load(self, file_path: PsdFilePathVO | str) -> object:
        file_path = AdapterPsdTools._resolve_path_str(file_path)
        info = self.get_psd_info(file_path)
        dtos = self.load_psd(file_path)
        psd_name = os.path.basename(file_path)
        world_uuid = uuid4()

        from modules.shared.src.scripting.taxonomy_scripting_world_entity import WorldEntity
        from modules.shared.src.common.taxonomy_common_vo import IdentityStatus
        from modules.shared.src.animator.taxonomy_animator_camera_vo import PixelDimension

        identity = PersistentIdentity(
            uuid=Uuid(world_uuid),
            name=psd_name,
            category="world",
            status=IdentityStatus.RESOLVED.value,
            metadata=IdentityMetadata(
                created_at=Timestamp.now(), updated_at=Timestamp.now(), version=1
            ),
        )
        resolution = PixelDimension(width=info.width, height=info.height)
        world = WorldEntity(identity=identity, resolution=resolution)

        layer_map: Dict[str, LayerEntity] = {}
        for dto in dtos:
            entity = self._map_dto_to_entity(dto)
            layer_map[dto.layer_id] = entity

        for dto in dtos:
            entity = layer_map[dto.layer_id]
            if dto.parent_id and dto.parent_id in layer_map:
                parent = layer_map[dto.parent_id]
                parent.children.append(entity)
                entity.parent_id = Uuid(dto.parent_id)
            else:
                world.calculate_add_layer(entity)

        return world

    def _map_dto_to_entity(self, dto: PsdLayerDataVO) -> LayerEntity:
        transform: Dict[str, object] = {
            "position": {
                "x": dto.left + dto.width / 2,
                "y": dto.top + dto.height / 2,
            },
            "size": {"width": dto.width, "height": dto.height},
            "opacity": dto.opacity / 255.0,
            "rotation": dto.oriented_angle,
            "scale": {"x": 1.0, "y": 1.0},
        }

        from modules.shared.src.common.taxonomy_common_vo import LayerKind
        kind = LayerKind.GROUP if dto.is_group else LayerKind.PIXEL

        metadata_dict = dto.metadata.copy() if dto.metadata else {}
        metadata_dict["blend_mode"] = self.get_blend_mode(dto.blend_mode_key).value
        if dto.raw_reference and not dto.is_group:
            pil_image = PsdToolsUtility.safe_composite(dto.raw_reference)
            if pil_image is not None:
                metadata_dict["image_data"] = pil_image

        entity = LayerEntity(
            layer_id=Uuid(dto.layer_id),
            name=LayerNameVO(dto.name),
            layer_type=kind,
            transform=transform,
            visible=dto.is_visible,
            blend_mode=RevealStyleVO.NONE,
            is_group=dto.is_group,
            metadata=metadata_dict,
            bounds=Bounds(
                x=float(dto.content_left),
                y=float(dto.content_top),
                width=float(dto.oriented_major),
                height=float(dto.oriented_minor),
                angle_degrees=float(dto.oriented_angle),
            ),
        )
        return entity

    def load_psd(self, file_path: PsdFilePathVO | str) -> List[PsdLayerDataVO]:
        from psd_tools import PSDImage

        file_path = AdapterPsdTools._resolve_path_str(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        psd = PSDImage.open(file_path)
        self._psd_cache[file_path] = psd
        dtos: List[PsdLayerDataVO] = []
        self._process_layers(psd, dtos, parent_id=None, depth=0)
        return dtos

    def _process_layers(
        self,
        parent_node: Iterable[PsdLayerProtocol],
        dtos: List[PsdLayerDataVO],
        parent_id: Optional[str] = None,
        depth: int = 0,
    ) -> None:
        for idx, layer in enumerate(parent_node):
            layer_id = self._generate_layer_id(layer, idx, depth)
            bbox = layer.bbox
            left, top, width, height = self._extract_bbox(bbox)
            content_left, content_top, content_width, content_height = (
                self._tight_content_bbox(layer)
            )
            # Fall back to full bbox if tight content detection yielded nothing.
            if content_width == 0 or content_height == 0:
                content_left, content_top, content_width, content_height = (
                    left,
                    top,
                    width,
                    height,
                )
            oriented_major, oriented_minor, oriented_angle = (
                self._oriented_extent(layer)
            )
            if oriented_major <= 0 or oriented_minor <= 0:
                oriented_major = float(content_width)
                oriented_minor = float(content_height)
                oriented_angle = 0.0
            blend_mode_key = self._extract_blend_mode_key(layer)
            is_text = self._is_text_layer(layer)
            is_clipping_mask = self._has_clipping_mask(layer)
            has_effects = self._has_layer_effects(layer)

            effects: List[str] = []
            if has_effects:
                effects = self._extract_layer_effects(layer)

            metadata: Dict[str, object] = {
                "depth": depth,
                "is_text": is_text,
                "is_clipping_mask": is_clipping_mask,
                "has_effects": has_effects,
                "kind": str(layer.kind) if hasattr(layer, "kind") else "unknown",
            }

            if is_text:
                metadata["text_info"] = self._extract_text_info(layer)

            dto = PsdLayerDataVO(
                name=layer.name or f"Layer_{layer_id}",
                layer_id=layer_id,
                is_visible=layer.visible,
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
                opacity=layer.opacity,
                blend_mode_key=blend_mode_key,
                parent_id=parent_id,
                is_group=layer.is_group(),
                child_layers=[],
                metadata=metadata,
                effects=effects,
                raw_reference=layer,
            )
            dtos.append(dto)

            if parent_id:
                for parent_dto in dtos:
                    if parent_dto.layer_id == parent_id:
                        parent_dto.child_layers.append(layer_id)
                        break

            if layer.is_group():
                self._process_layers(layer, dtos, parent_id=layer_id, depth=depth + 1)

    def _generate_layer_id(self, layer: object, idx: int, depth: int) -> str:
        layer_id = getattr(layer, "layer_id", None)
        if isinstance(layer_id, int) and layer_id >= 0:
            return f"layer_{layer_id}"
        return f"layer_{depth}_{idx}"

    def _extract_bbox(
        self, bbox: Optional[Tuple[int, int, int, int]]
    ) -> Tuple[int, int, int, int]:
        if bbox is None:
            return (0, 0, 0, 0)
        left, top, right, bottom = bbox
        width = max(0, right - left)
        height = max(0, bottom - top)
        return (left, top, width, height)

    def _tight_content_bbox(self, layer: PsdLayerProtocol) -> Tuple[int, int, int, int]:
        """Content (inked) bounding box: min/max extent of non-transparent
        pixels, in document coordinates. Disregards transparent padding so an
        object's true aspect ratio is recovered even when its full bbox is
        padded with empty space. Falls back to the full bbox on failure."""
        try:
            pil_image = layer.composite()
            if pil_image is None:
                return (0, 0, 0, 0)
            if pil_image.mode != "RGBA":
                pil_image = pil_image.convert("RGBA")
            arr = np.asarray(pil_image)
            alpha = arr[:, :, 3]
            rows = np.where(np.count_nonzero(alpha, axis=1) > 0)[0]
            cols = np.where(np.count_nonzero(alpha, axis=0) > 0)[0]
            if rows.size == 0 or cols.size == 0:
                return (0, 0, 0, 0)
            layer_bbox = layer.bbox
            if layer_bbox is None:
                return (0, 0, 0, 0)
            base_left, base_top = layer_bbox[0], layer_bbox[1]
            c_left = int(cols.min())
            c_top = int(rows.min())
            c_right = int(cols.max()) + 1
            c_bottom = int(rows.max()) + 1
            return (
                base_left + c_left,
                base_top + c_top,
                c_right - c_left,
                c_bottom - c_top,
            )
        except Exception:
            return (0, 0, 0, 0)

    def _oriented_extent(self, layer: PsdLayerProtocol) -> Tuple[float, float, float]:
        """Oriented (rotation-invariant) extent of the inked shape via PCA on
        non-transparent pixels. Returns (major_len, minor_len, angle_deg) where
        major_len >= minor_len. Unlike the AABB, this recovers the true
        elongation and orientation of a rotated/m tilted object."""
        try:
            pil_image = layer.composite()
            if pil_image is None:
                return (0.0, 0.0, 0.0)
            if pil_image.mode != "RGBA":
                pil_image = pil_image.convert("RGBA")
            arr = np.asarray(pil_image)
            alpha = arr[:, :, 3]
            ys, xs = np.where(alpha > 0)
            if xs.size < 2:
                return (0.0, 0.0, 0.0)
            pts = np.column_stack([xs, ys]).astype(float)
            cov = np.cov(pts.T)
            w, v = np.linalg.eigh(cov)
            # project onto eigenvectors to get the true extent along each axis
            proj = pts @ v
            major = float(proj[:, 1].max() - proj[:, 1].min())
            minor = float(proj[:, 0].max() - proj[:, 0].min())
            angle = float(np.degrees(np.arctan2(v[1, 1], v[0, 1])) % 180)
            if minor > major:
                major, minor = minor, major
            return (major, minor, angle)
        except Exception:
            return (0.0, 0.0, 0.0)

    def _extract_blend_mode_key(self, layer: object) -> str:
        if not hasattr(layer, "blend_mode"):
            return "norm"
        mode = layer.blend_mode
        if hasattr(mode, "name"):
            mode_name = mode.name.lower()
            for key, blend_mode in BLEND_MODE_MAP.items():
                if blend_mode.value == mode_name:
                    return key
            return mode_name
        return str(mode).lower()

    def _is_text_layer(self, layer: object) -> bool:
        if hasattr(layer, "kind"):
            return layer.kind == "type"
        return False

    def _has_clipping_mask(self, layer: object) -> bool:
        if hasattr(layer, "clipping_mask"):
            return layer.clipping_mask is not None
        return False

    def _has_layer_effects(self, layer: object) -> bool:
        if hasattr(layer, "effects"):
            return len(layer.effects) > 0 if layer.effects else False
        return False

    def _extract_layer_effects(self, layer: object) -> List[str]:
        effects: List[str] = []
        if hasattr(layer, "effects") and layer.effects:
            for effect in layer.effects:
                if hasattr(effect, "kind"):
                    effects.append(effect.kind)
                else:
                    effects.append(str(effect))
        return effects

    def _extract_text_info(self, layer: object) -> Dict[str, object]:
        info: Dict[str, object] = {}
        if hasattr(layer, "transform"):
            info["has_transform"] = True
        return info

    def get_psd_info(self, file_path: PsdFilePathVO | str) -> PsdInfoVO:
        from psd_tools import PSDImage

        file_path = AdapterPsdTools._resolve_path_str(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        psd = PSDImage.open(file_path)
        layer_count = len(list(psd.descendants()))
        return PsdInfoVO(
            has_layers=layer_count > 0,
            width=int(psd.width),
            height=int(psd.height),
            layer_count=layer_count,
        )

    def _extract_dpi(self, psd: object) -> Dict[str, object]:
        result: Dict[str, object] = {"dpi": 72, "dpi_x": 72, "dpi_y": 72}
        if hasattr(psd, "resolution_info") and psd.resolution_info:
            res_info = psd.resolution_info
            if hasattr(res_info, "horizontal"):
                result["dpi_x"] = float(res_info.horizontal)
            if hasattr(res_info, "vertical"):
                result["dpi_y"] = float(res_info.vertical)
            result["dpi"] = result["dpi_x"]
        return result

    def extract_layer_image(
        self, file_path: PsdFilePathVO | str, layer_id: str, apply_effects: bool = True
    ) -> Optional[np.ndarray]:
        file_path = AdapterPsdTools._resolve_path_str(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        if file_path not in self._psd_cache:
            self.load_psd(file_path)

        psd = self._psd_cache[file_path]
        layer = self._find_layer_by_id(psd, layer_id)
        if layer is None:
            raise ValueError(f"Layer '{layer_id}' not found in PSD")

        return self._rasterize_layer(layer, apply_effects)

    def _find_layer_by_id(self, psd: PsdDocumentProtocol, layer_id: str) -> Optional[PsdLayerProtocol]:
        for layer in psd.descendants():
            if hasattr(layer, "layer_id") and f"layer_{layer.layer_id}" == layer_id:
                return layer
        return None

    def _rasterize_layer(
        self, layer: PsdLayerProtocol, apply_effects: bool = True
    ) -> Optional[np.ndarray]:
        try:
            pil_image = layer.composite(apply_effects=apply_effects)
            if pil_image is None:
                return None
            if pil_image.mode != "RGBA":
                pil_image = pil_image.convert("RGBA")
            return np.array(pil_image)
        except Exception:
            return None

    def extract_all_layer_images(
        self, file_path: PsdFilePathVO | str, apply_effects: bool = True
    ) -> Dict[str, Optional[np.ndarray]]:
        file_path = AdapterPsdTools._resolve_path_str(file_path)
        if file_path not in self._psd_cache:
            self.load_psd(file_path)

        psd = self._psd_cache[file_path]
        images: Dict[str, Optional[np.ndarray]] = {}

        for layer in psd.descendants():
            layer_id = (
                f"layer_{layer.layer_id}"
                if hasattr(layer, "layer_id")
                else f"layer_{id(layer)}"
            )
            images[layer_id] = self._rasterize_layer(layer, apply_effects)

        return images

    def get_blend_mode(self, blend_mode_key: BlendModeKeyVO | str) -> BlendMode:
        key = blend_mode_key.value if isinstance(blend_mode_key, BlendModeKeyVO) else blend_mode_key
        return BLEND_MODE_MAP.get(key, BlendMode.NORMAL)

    def health_check(self) -> bool:
        return PsdToolsUtility.psd_tools_available()

    def clear_cache(self) -> None:
        self._psd_cache.clear()

    def open(self, _path: PsdFilePathVO) -> VisualLayer:
        return VisualLayer(
            layer_id=LayerId(str(_path.value)),
            name=LayerName(value=os.path.basename(str(_path.value))),
            z_layer=ZLayer(0),
            bounds=Bounds(),
        )

    def get_layers(self, _handle: VisualLayer) -> List[VisualLayer]:
        return [_handle]

    def load_psd_for_input(self, file_path: PsdFilePathVO | str) -> List[VisualLayer]:
        file_path = AdapterPsdTools._resolve_path_str(file_path)
        dtos = self.load_psd(file_path)
        layers: List[VisualLayer] = []
        num_layers = len(dtos)
        for idx, dto in enumerate(dtos):
            z = AdapterPsdTools._z_layer_for_index(idx, num_layers)

            layers.append(
                VisualLayer(
                    layer_id=LayerId(dto.layer_id),
                    name=LayerName(value=dto.name),
                    z_layer=z,
                    bounds=Bounds(
                        x=float(dto.content_left),
                        y=float(dto.content_top),
                        # Use the rotation-invariant oriented extent so a
                        # tilted/streak object is measured by its true
                        # elongation, not the inflated AABB.
                        width=float(dto.oriented_major),
                        height=float(dto.oriented_minor),
                        angle_degrees=float(dto.oriented_angle),
                    ),
                )
            )
        return layers


class PsdToolsUtility:
    @staticmethod
    def psd_tools_available() -> bool:
        return importlib.util.find_spec("psd_tools") is not None

    @staticmethod
    def safe_composite(layer_ref: object) -> object:
        if not hasattr(layer_ref, "composite"):
            return None
        try:
            return layer_ref.composite()
        except Exception:
            return None
