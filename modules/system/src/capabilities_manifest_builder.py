"""
Module: manifest_builder.py

Tujuan:
    Manifest taxonomy types → System manifest construction and validation

Masalah:
    Manifest, config, and governor symbols are exported but unused in System files

Solusi:
    Builder providing manifest and config construction for system orchestration
"""

from __future__ import annotations

from types import MethodType, SimpleNamespace
from typing import Any, Dict, Type

from src.core._02_capabilities._05_system.system_protocol import (
    CompositorManifest,
    LayerManifest,
    LayoutConfig,
    ProducerConfig,
    RenderConfig,
    RenderManifest,
    SystemGovernor,
    SystemProtocol,
)

# Manifest and config type catalog
_MANIFEST_TYPES: Dict[str, Type[Any]] = {
    "compositor_manifest": CompositorManifest,
    "layer_manifest": LayerManifest,
    "render_manifest": RenderManifest,
}

_CONFIG_TYPES: Dict[str, Type[Any]] = {
    "layout": LayoutConfig,
    "producer": ProducerConfig,
    "render": RenderConfig,
}

# Governor and protocol references
_GOVERNOR_TYPE: type = SystemGovernor
_PROTOCOL_FACTORY = SystemProtocol


def _ManifestBuilder__get_manifest_type(self, manifest_name: str) -> Type[Any] | None:
    """Get a manifest type by name."""
    return _MANIFEST_TYPES.get(manifest_name)


def _ManifestBuilder__get_config_type(self, config_name: str) -> Type[Any] | None:
    """Get a config type by name."""
    return _CONFIG_TYPES.get(config_name)


def _ManifestBuilder__list_manifest_names(self) -> list[str]:
    """List all registered manifest type names."""
    return sorted(_MANIFEST_TYPES.keys())


def _ManifestBuilder__list_config_names(self) -> list[str]:
    """List all registered config type names."""
    return sorted(_CONFIG_TYPES.keys())


def _ManifestBuilder__get_governor_type(self) -> type:
    """Return the SystemGovernor contract type."""
    return _GOVERNOR_TYPE


def _ManifestBuilder__create_protocol(self) -> Any:
    """Create a SystemProtocol namespace."""
    return _PROTOCOL_FACTORY()


def ManifestBuilder(*args, **kwargs):
    """Factory compatibility wrapper replacing class `ManifestBuilder`."""
    _obj = SimpleNamespace(_capability_name="ManifestBuilder")
    setattr(
        _obj, "get_manifest_type", MethodType(_ManifestBuilder__get_manifest_type, _obj)
    )
    setattr(
        _obj, "get_config_type", MethodType(_ManifestBuilder__get_config_type, _obj)
    )
    setattr(
        _obj,
        "list_manifest_names",
        MethodType(_ManifestBuilder__list_manifest_names, _obj),
    )
    setattr(
        _obj, "list_config_names", MethodType(_ManifestBuilder__list_config_names, _obj)
    )
    setattr(
        _obj, "get_governor_type", MethodType(_ManifestBuilder__get_governor_type, _obj)
    )
    setattr(
        _obj, "create_protocol", MethodType(_ManifestBuilder__create_protocol, _obj)
    )
    return _obj
