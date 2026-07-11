"""
Module: Adapter_PsdTools.py

Tujuan:
    Implementasi PsdInputPort menggunakan library psd-tools untuk parsing file PSD.

Masalah:
    PSD adalah format biner yang kompleks. Sistem perlu mengekstrak hierarki layer, blend mode, dan data gambar tanpa harus mengimplementasikan parser dari nol.

Solusi:
    AdapterPsdTools membungkus psd-tools untuk menyediakan ekstraksi layer tree, pemetaan blend mode ke domain enum, dan rasterisasi layer ke numpy.
"""

import os
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
from uuid import uuid4

import numpy as np

from modules.shared.src.scripting.contract_psd_reader_port import (
    PsdInputPort,
    PsdReaderPort,
)
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import PsdFilePathVO
from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.compositor.taxonomy_compositor_layer_vo import LayerName
from modules.shared.src.common.taxonomy_base_vo import ZLayer
from modules.shared.src.common.taxonomy_common_vo import LayerId, BlendMode


# Mapping from PSD blend mode keys to our BlendMode enum
# PSD uses specific 4-character codes internally
BLEND_MODE_MAP = {
    # Normal group
    "norm": BlendMode.NORMAL,
    "pass": BlendMode.NORMAL,  # Pass Through (groups)
    # Darken group
    "dark": BlendMode.DARKEN,
    "mul ": BlendMode.MULTIPLY,
    "idiv": BlendMode.COLOR_BURN,
    "lbrn": BlendMode.LINEAR_BURN,
    # Lighten group
    "lite": BlendMode.LIGHTEN,
    "scrn": BlendMode.SCREEN,
    "div ": BlendMode.COLOR_DODGE,
    "lddg": BlendMode.LINEAR_DODGE,
    "add ": BlendMode.ADD,
    # Contrast group
    "over": BlendMode.OVERLAY,
    "sLit": BlendMode.SOFT_LIGHT,
    "hLit": BlendMode.HARD_LIGHT,
    "vLit": BlendMode.VIVID_LIGHT,
    "lLit": BlendMode.LINEAR_LIGHT,
    "pLit": BlendMode.PIN_LIGHT,
    "hMix": BlendMode.HARD_MIX,
    # Inversion group
    "diff": BlendMode.DIFFERENCE,
    "smud": BlendMode.EXCLUSION,
    "fsub": BlendMode.SUBTRACT,
    "fdiv": BlendMode.DIVIDE,
    # Component group
    "hue ": BlendMode.HUE,
    "sat ": BlendMode.SATURATION,
    "colr": BlendMode.COLOR,
    "lum ": BlendMode.LUMINOSITY,
}


class PsdLayerDTO:
    """Data Transfer Object for PSD layer information."""

    def __init__(
        self,
        name: str,
        layer_id: str,
        is_visible: bool,
        left: int,
        top: int,
        width: int,
        height: int,
        opacity: int,
        blend_mode_key: str,
        parent_id: Optional[str] = None,
        is_group: bool = False,
        child_layers: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        effects: Optional[List[str]] = None,
        raw_reference: Any = None,
    ):
        self.name = name
        self.layer_id = layer_id
        self.is_visible = is_visible
        self.left = left
        self.top = top
        self.width = width
        self.height = height
        self.opacity = opacity
        self.blend_mode_key = blend_mode_key
        self.parent_id = parent_id
        self.is_group = is_group
        self.child_layers = child_layers or []
        self.metadata = metadata or {}
        self.effects = effects or []
        self.raw_reference = raw_reference


class AdapterMixin:
    """Mixin providing adapter metadata utilities."""

    def get_adapter_info(self) -> Any:
        return None


class AdapterPsdTools(PsdInputPort, AdapterMixin, PsdReaderPort):
    """
    Adapter for reading PSD files using the psd-tools library.

    Provides comprehensive PSD parsing including:
    - Layer tree extraction with hierarchy
    - Blend mode translation to domain enum
    - Image rasterization to numpy arrays
    - Metadata extraction (DPI, color mode, etc.)
    - Edge case handling (clipping masks, text layers)
    """

    def __init__(self):
        """Initialize the adapter with caching support."""
        self._psd_cache: Dict[str, Any] = {}

    def validate_psd(self, file_path: str) -> bool:
        file_path = str(file_path)
        if not os.path.exists(file_path):
            return False
        if not file_path.lower().endswith((".psd", ".psb", ".pdd")):
            return False
        try:
            from psd_tools import PSDImage
            psd = PSDImage.open(file_path)
            return psd is not None
        except Exception:
            return False

    def load(self, file_path: str) -> Any:
        file_path = str(file_path)
        info = self.get_psd_info(file_path)
        dtos = self.load_psd(file_path)
        psd_name = os.path.basename(file_path)
        world_uuid = uuid4()

        from modules.shared.src.scripting.taxonomy_scripting_world_entity import WorldEntity
        from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
            PersistentIdentity,
            IdentityStatus,
            IdentityMetadata,
            Resolution,
        )

        identity = PersistentIdentity(
            uuid=Uuid(world_uuid),
            name=psd_name,
            category="world",
            status=IdentityStatus.ACTIVE,
            metadata=IdentityMetadata(
                created_at=datetime.now(), updated_at=datetime.now(), version=1
            ),
        )
        resolution = Resolution(
            width=info.get("width", 800), height=info.get("height", 600)
        )
        world = WorldEntity(identity=identity, resolution=resolution)

        layer_map: Dict[str, Any] = {}
        for dto in dtos:
            entity = self._map_dto_to_entity(dto)
            layer_map[dto.layer_id] = entity

        for dto in dtos:
            entity = layer_map[dto.layer_id]
            if dto.parent_id and dto.parent_id in layer_map:
                parent = layer_map[dto.parent_id]
                parent.children.append(entity)
                entity.parent_id = LayerId(dto.parent_id)
            else:
                world.calculate_add_layer(entity)

        return world

    def _map_dto_to_entity(self, dto: PsdLayerDTO) -> Any:
        from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
            Opacity,
            Transform,
            Vector2,
            Angle,
        )

        opacity_vo = Opacity.from_255(dto.opacity)
        center_x = dto.left + dto.width / 2
        center_y = dto.top + dto.height / 2

        transform = Transform(
            position=Vector2(center_x, center_y),
            size=Vector2(dto.width, dto.height),
            opacity=opacity_vo,
            rotation=Angle.zero(),
            scale=Vector2(1.0, 1.0),
        )

        from modules.shared.src.common.taxonomy_common_vo import LayerKind
        kind = LayerKind.GROUP if dto.is_group else LayerKind.PIXEL

        metadata_dict = dto.metadata.copy() if dto.metadata else {}
        if dto.raw_reference and not dto.is_group:
            try:
                pil_image = dto.raw_reference.composite()
                if pil_image:
                    metadata_dict["image_data"] = pil_image
            except Exception:
                pass

        from modules.shared.src.scripting.taxonomy_scripting_psd_vo import LayerEntity
        entity = LayerEntity(
            layer_id=LayerId(dto.layer_id),
            name=dto.name,
            layer_type=kind,
            transform=transform,
            visible=dto.is_visible,
            blend_mode=self.get_blend_mode(dto.blend_mode_key),
            is_group=dto.is_group,
            metadata=metadata_dict,
        )
        return entity

    def load_psd(self, file_path: str) -> List[PsdLayerDTO]:
        from psd_tools import PSDImage

        file_path = str(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        try:
            psd = PSDImage.open(file_path)
            self._psd_cache[file_path] = psd
            dtos: List[PsdLayerDTO] = []
            self._process_layers(psd, dtos, parent_id=None, depth=0)
            return dtos
        except Exception as e:
            raise ValueError(f"Failed to load PSD: {e}")

    def _process_layers(
        self,
        parent_node: Any,
        dtos: List[PsdLayerDTO],
        parent_id: Optional[str] = None,
        depth: int = 0,
    ) -> None:
        for idx, layer in enumerate(parent_node):
            layer_id = self._generate_layer_id(layer, idx, depth)
            bbox = layer.bbox
            left, top, width, height = self._extract_bbox(bbox)
            blend_mode_key = self._extract_blend_mode_key(layer)
            is_text = self._is_text_layer(layer)
            is_clipping_mask = self._has_clipping_mask(layer)
            has_effects = self._has_layer_effects(layer)

            effects: List[str] = []
            if has_effects:
                effects = self._extract_layer_effects(layer)

            metadata: Dict[str, Any] = {
                "depth": depth,
                "is_text": is_text,
                "is_clipping_mask": is_clipping_mask,
                "has_effects": has_effects,
                "kind": str(layer.kind) if hasattr(layer, "kind") else "unknown",
            }

            if is_text:
                metadata["text_info"] = self._extract_text_info(layer)

            dto = PsdLayerDTO(
                name=layer.name or f"Layer_{layer_id}",
                layer_id=layer_id,
                is_visible=layer.visible,
                left=left,
                top=top,
                width=width,
                height=height,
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

    def _generate_layer_id(self, layer: Any, idx: int, depth: int) -> str:
        if hasattr(layer, "layer_id") and layer.layer_id is not None:
            return f"layer_{layer.layer_id}"
        return f"layer_{depth}_{idx}_{id(layer)}"

    def _extract_bbox(
        self, bbox: Optional[Tuple[int, int, int, int]]
    ) -> Tuple[int, int, int, int]:
        if bbox is None:
            return (0, 0, 0, 0)
        left, top, right, bottom = bbox
        width = max(0, right - left)
        height = max(0, bottom - top)
        return (left, top, width, height)

    def _extract_blend_mode_key(self, layer: Any) -> str:
        try:
            if hasattr(layer, "blend_mode"):
                mode = layer.blend_mode
                if hasattr(mode, "name"):
                    mode_name = mode.name.lower()
                    for key, blend_mode in BLEND_MODE_MAP.items():
                        if blend_mode.value == mode_name:
                            return key
                    return mode_name
                return str(mode).lower()
        except Exception:
            pass
        return "norm"

    def _is_text_layer(self, layer: Any) -> bool:
        if hasattr(layer, "kind"):
            return layer.kind == "type"
        return False

    def _has_clipping_mask(self, layer: Any) -> bool:
        if hasattr(layer, "clipping_mask"):
            return layer.clipping_mask is not None
        return False

    def _has_layer_effects(self, layer: Any) -> bool:
        if hasattr(layer, "effects"):
            return len(layer.effects) > 0 if layer.effects else False
        return False

    def _extract_layer_effects(self, layer: Any) -> List[str]:
        effects: List[str] = []
        if hasattr(layer, "effects") and layer.effects:
            for effect in layer.effects:
                if hasattr(effect, "kind"):
                    effects.append(effect.kind)
                else:
                    effects.append(str(effect))
        return effects

    def _extract_text_info(self, layer: Any) -> Dict[str, Any]:
        info: Dict[str, Any] = {}
        if hasattr(layer, "resource_dict") and layer.resource_dict:
            pass
        if hasattr(layer, "transform"):
            info["has_transform"] = True
        return info

    def get_psd_info(self, file_path: str) -> Dict[str, Any]:
        from psd_tools import PSDImage

        file_path = str(file_path)
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        try:
            psd = PSDImage.open(file_path)
            color_mode_map = {
                0: "Bitmap",
                1: "Grayscale",
                2: "Indexed",
                3: "RGB",
                4: "CMYK",
                7: "Multichannel",
                8: "Duotone",
                9: "Lab",
            }
            dpi_info = self._extract_dpi(psd)
            return {
                "width": psd.width,
                "height": psd.height,
                "layer_count": len(list(psd.descendants())),
                "color_mode": color_mode_map.get(
                    psd.color_mode, f"Unknown ({psd.color_mode})"
                ),
                "color_mode_code": psd.color_mode,
                "channels": psd.channels,
                "depth": psd.depth,
                "dpi": dpi_info["dpi"],
                "dpi_x": dpi_info["dpi_x"],
                "dpi_y": dpi_info["dpi_y"],
                "has_transparency": psd.channels > 3,
                "is_large_document": file_path.lower().endswith(".psb"),
            }
        except Exception as e:
            raise ValueError(f"Failed to get PSD info: {e}")

    def _extract_dpi(self, psd: Any) -> Dict[str, Any]:
        result: Dict[str, Any] = {"dpi": 72, "dpi_x": 72, "dpi_y": 72}
        try:
            if hasattr(psd, "resolution_info") and psd.resolution_info:
                res_info = psd.resolution_info
                if hasattr(res_info, "horizontal"):
                    result["dpi_x"] = float(res_info.horizontal)
                if hasattr(res_info, "vertical"):
                    result["dpi_y"] = float(res_info.vertical)
                result["dpi"] = result["dpi_x"]
        except Exception:
            pass
        return result

    def extract_layer_image(
        self, file_path: str, layer_id: str, apply_effects: bool = True
    ) -> Optional[np.ndarray]:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"PSD file not found: {file_path}")

        if file_path not in self._psd_cache:
            self.load_psd(file_path)

        psd = self._psd_cache[file_path]
        layer = self._find_layer_by_id(psd, layer_id)
        if layer is None:
            raise ValueError(f"Layer '{layer_id}' not found in PSD")

        return self._rasterize_layer(layer, apply_effects)

    def _find_layer_by_id(self, psd: Any, layer_id: str) -> Optional[Any]:
        for layer in psd.descendants():
            if hasattr(layer, "layer_id") and f"layer_{layer.layer_id}" == layer_id:
                return layer
        return None

    def _rasterize_layer(
        self, layer: Any, apply_effects: bool = True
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
        self, file_path: str, apply_effects: bool = True
    ) -> Dict[str, Optional[np.ndarray]]:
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

    def get_blend_mode(self, blend_mode_key: str) -> BlendMode:
        return BLEND_MODE_MAP.get(blend_mode_key, BlendMode.NORMAL)

    def health_check(self) -> bool:
        try:
            import psd_tools
            return True
        except ImportError:
            return False

    def clear_cache(self) -> None:
        self._psd_cache.clear()

    def open(self, _path: PsdFilePathVO) -> VisualLayer:
        return VisualLayer(
            layer_id=LayerId(str(_path.value)),
            name=LayerName(value=os.path.basename(str(_path.value))),
            z_layer=ZLayer(0),
        )

    def get_layers(self, _handle: VisualLayer) -> List[VisualLayer]:
        return [_handle]

    def load_psd_for_input(self, file_path: str) -> List[VisualLayer]:
        dtos = self.load_psd(file_path)
        layers: List[VisualLayer] = []
        for dto in dtos:
            layers.append(
                VisualLayer(
                    layer_id=LayerId(dto.layer_id),
                    name=LayerName(value=dto.name),
                    z_layer=ZLayer(0),
                )
            )
        return layers
