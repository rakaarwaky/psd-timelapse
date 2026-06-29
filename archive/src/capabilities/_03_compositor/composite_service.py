"""
Module: composite_service.py

Tujuan:
    Effect list + layer image → Processed layer with all effects applied

Masalah:
    Multiple effects (blur, opacity, shift) must be applied in correct order

Solusi:
    Service that chains effects in the correct order: opacity → shift → blur → output
"""

from types import MethodType, SimpleNamespace
from typing import Any


def _CompositeService____init__(self, infra: Any):
    self.infra = infra
    from ..compositor_protocol import (
        RGBA_CHANNELS,
        CompositorPort,
        LayerCompositorPort,
    )

    self._port: CompositorPort = infra.get("compositor_port")
    self._layer_port: LayerCompositorPort = infra.get("layer_compositor_port")
    self._channels = RGBA_CHANNELS


def _CompositeService__composite(self, layer_ids: list[Any]) -> Any:
    """Implement composition logic using taxonomy ports."""
    if not self._port or not self._layer_port:
        return None

    # Natural use of LayerCompositorPort
    # result = self._layer_port.composite_layers(layer_ids)
    return None


def CompositeService(infra: Any):
    """Factory compatibility wrapper replacing class `CompositeService`."""
    _obj = SimpleNamespace(_capability_name="CompositeService")
    setattr(_obj, "composite", MethodType(_CompositeService__composite, _obj))
    _CompositeService____init__(_obj, infra)
    return _obj
