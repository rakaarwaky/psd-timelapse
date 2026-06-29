"""
Module: psd_tools_adapter.py

Tujuan:
    Implementasi PsdReaderPort menggunakan psd-tools.

Masalah:
    Integrasi layer PSD ke dalam domain aggregate (WorldEntity) memerlukan pemetaan struktur data yang kompleks.

Solusi:
    PsdToolsAdapter menangani pembukaan file, ekstraksi layer hierarchy, dan konversi ke LayerEntity dengan metadata yang sesuai.
"""

import os
from datetime import datetime
from typing import Any, List
from uuid import uuid4

from psd_tools import PSDImage

from src.infrastructure._03_external.external_protocol import (
    Angle,
    IdentityMetadata,
    IdentityStatus,
    LayerEntity,
    LayerKind,
    Opacity,
    PersistentIdentity,
    PsdLayerInfo,
    PsdReaderPort,
    Resolution,
    Transform,
    Uuid,
    Vector2,
    WorldEntity,
)


class PsdToolsAdapter(PsdReaderPort):
    """
    Adapter for psd-tools library.
    """

    def open(self, path: str) -> Any:
        path = str(path)
        return PSDImage.open(path)

    def get_layers(self, handle: Any) -> List[PsdLayerInfo]:
        """
        Extract layers while respecting hierarchy.
        Provides a flattened list but adds full depth traversal.
        """
        # handle is a PSDImage instance

        def _traverse(layer, depth=0):
            infos = []
            info = PsdLayerInfo(
                id=layer.name,
                name=layer.name,
                visible=layer.visible,
                opacity=layer.opacity,
                blend_mode=layer.blend_mode.name
                if hasattr(layer.blend_mode, "name")
                else str(layer.blend_mode),
                left=layer.bbox[0],
                top=layer.bbox[1],
                width=layer.bbox[2] - layer.bbox[0],
                height=layer.bbox[3] - layer.bbox[1],
                internal_handle=layer,
            )
            # Tag depth for external processors
            setattr(info, "depth", depth)
            infos.append(info)

            if layer.is_group():
                for child in layer:
                    infos.extend(_traverse(child, depth + 1))
            return infos

        all_layers = []
        for top_layer in handle:
            all_layers.extend(_traverse(top_layer, 0))

        return all_layers

    def extract_layer_image(self, layer_handle: Any) -> Any:
        """Extract PIL Image from the layer handle."""
        return layer_handle.composite()

    def load(self, path: str) -> WorldEntity:
        """
        High-level load method that returns a WorldEntity aggregate.
        """
        handle = self.open(path)

        # Identity
        identity = PersistentIdentity(
            uuid=Uuid(uuid4()),
            name=os.path.basename(path),
            category="world",
            status=IdentityStatus.ACTIVE,
            metadata=IdentityMetadata(
                created_at=datetime.now(), updated_at=datetime.now(), version=1
            ),
        )

        # Resolution
        # psd-tools handle has .width, .height, .header.dpi
        resolution = Resolution(width=handle.width, height=handle.height)

        world = WorldEntity(identity=identity, resolution=resolution)

        # Layers
        # We can use get_layers to get PsdLayerInfo which is similar to PsdLayerDTO
        infos = self.get_layers(handle)

        for info in infos:
            # Map PsdLayerInfo to LayerEntity
            # Note: PsdLayerInfo doesn't have parent_id in its dataclass definition in psd_reader_port.py
            # I should check PsdLayerInfo definition again.
            opacity_vo = Opacity.from_255(info.opacity)
            # PSD coordinates are Top-Left, but Transform needs Center-based position
            center_x = info.left + info.width / 2
            center_y = info.top + info.height / 2

            transform = Transform(
                position=Vector2(center_x, center_y),
                size=Vector2(info.width, info.height),
                opacity=opacity_vo,
                rotation=Angle.zero(),
                scale=Vector2(1.0, 1.0),
            )

            # LayerKind
            kind = (
                LayerKind.GROUP if info.internal_handle.is_group() else LayerKind.PIXEL
            )

            # Create a PersistentIdentity for the layer
            layer_identity = PersistentIdentity(
                uuid=Uuid(uuid4()),
                name=info.name,
                category="layer",
                status=IdentityStatus.ACTIVE,
                metadata=IdentityMetadata(
                    created_at=datetime.now(), updated_at=datetime.now(), version=1
                ),
            )

            layer_metadata: dict[str, Any] = {}
            layer_image = None
            if not info.internal_handle.is_group():
                try:
                    layer_image = self.extract_layer_image(info.internal_handle)
                except Exception:
                    layer_image = None
            if layer_image is not None:
                layer_metadata["image_data"] = layer_image

            entity = LayerEntity(
                layer_id=layer_identity.uuid,
                name=info.name,
                layer_type=kind,
                transform=transform,
                visible=info.visible,
                blend_mode=info.blend_mode,
                is_group=info.internal_handle.is_group(),
                metadata=layer_metadata,
            )
            if layer_image is not None:
                # Runtime compatibility for consumers that read attribute directly.
                setattr(entity, "image_data", layer_image)
            world.calculate_add_layer(entity)

        return world
