"""
Module: type_registry.py

Tujuan:
    Base taxonomy types → Centralized type reference registry

Masalah:
    Base types, entities, and generic type variables are exported by the
    System protocol but never referenced in any System file

Solusi:
    Registry module cataloging base taxonomy types for introspection,
    validation, and runtime type checks
"""

from __future__ import annotations

from typing import Any, Dict, Type

from src.core._02_capabilities._05_system.system_protocol import (
    AnimatorEntity,
    BaseAggregate,
    BaseFloatValue,
    BaseIntValue,
    BaseStringValue,
    CompositeLayerKind,
    E,
    ImageLike,
    LogLevel,
    PsdLayerKind,
    RevealMask,
    T,
    Validation,
    VisualPassType,
)

# Base value types
_BASE_VALUE_TYPES: Dict[str, Type[Any]] = {
    "float": BaseFloatValue,
    "int": BaseIntValue,
    "string": BaseStringValue,
}

# Entity and aggregate types
_ENTITY_TYPES: Dict[str, Type[Any]] = {
    "animator": AnimatorEntity,
    "base_aggregate": BaseAggregate,
}

# Enum/discriminator types
_DISCRIMINATOR_TYPES: Dict[str, Type[Any]] = {
    "composite_layer_kind": CompositeLayerKind,
    "log_level": LogLevel,
    "psd_layer_kind": PsdLayerKind,
    "visual_pass_type": VisualPassType,
}

# Special types
_SPECIAL_TYPES: Dict[str, Any] = {
    "image_like": ImageLike,
    "reveal_mask": RevealMask,
    "validation": Validation,
    "generic_T": T,
    "generic_E": E,
}

# Full type catalog
_ALL_TYPES: Dict[str, Any] = {
    **_BASE_VALUE_TYPES,
    **_ENTITY_TYPES,
    **_DISCRIMINATOR_TYPES,
    **_SPECIAL_TYPES,
}


def get_type(name: str) -> Type[Any] | None:
    """Look up a taxonomy type by registry name."""
    return _ALL_TYPES.get(name)


def list_type_names() -> list[str]:
    """List all registered type names."""
    return sorted(_ALL_TYPES.keys())


def get_base_value_types() -> Dict[str, Type[Any]]:
    """Get the base value type catalog."""
    return dict(_BASE_VALUE_TYPES)


def get_entity_types() -> Dict[str, Type[Any]]:
    """Get the entity type catalog."""
    return dict(_ENTITY_TYPES)


def get_discriminator_types() -> Dict[str, Type[Any]]:
    """Get the discriminator/enum type catalog."""
    return dict(_DISCRIMINATOR_TYPES)


def is_valid_base_value(obj: Any, kind: str) -> bool:
    """Check if an object is an instance of a specific base value type."""
    base_type = _BASE_VALUE_TYPES.get(kind)
    if base_type is None:
        return False
    return isinstance(obj, base_type)
