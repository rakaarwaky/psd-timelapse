"""
Module: entity_mapper.py

Tujuan:
    Raw data → Domain entities (PSD→Layer, Config→Settings, etc.)

Masalah:
    External data formats must be mapped to domain entities without coupling

Solusi:
    Central mapper that transforms between external data representations and domain entities
"""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from typing import Any, Dict, List, Type, TypeVar

from modules.shared.src.animator.taxonomy_animator_domain_vo import LayerEntity
from src.core._02_capabilities._05_system.system_protocol import RenderConfigEntity  # UNRESOLVED

TEntity = TypeVar("TEntity")
TDto = TypeVar("TDto")

# ============================================================
# Generic Mapper Functions
# ============================================================


def serialize_value(value: Any) -> Any:
    """Serialize a value for JSON compatibility."""
    if value is None:
        return None

    if isinstance(value, (str, int, float, bool)):
        return value

    if isinstance(value, dict):
        return {k: serialize_value(v) for k, v in value.items()}

    if isinstance(value, (list, tuple)):
        return [serialize_value(v) for v in value]

    if hasattr(value, "to_dict"):
        return value.to_dict()

    if is_dataclass(value):
        return asdict(value)  # type: ignore[arg-type]

    return str(value)


def to_dto(entity: Any) -> Dict[str, Any]:
    """
    Convert entity to dictionary/DTO representation.
    """
    if hasattr(entity, "to_dict"):
        return entity.to_dict()

    if is_dataclass(entity):
        return asdict(entity)  # type: ignore[arg-type]

    if hasattr(entity, "__dict__"):
        result = {}
        for key, value in entity.__dict__.items():
            if not key.startswith("_"):
                result[key] = serialize_value(value)
        return result

    raise ValueError(f"Cannot convert {type(entity).__name__} to DTO")


def from_dto(dto: Dict[str, Any], entity_class: Type[TEntity]) -> TEntity:
    """
    Convert dictionary/DTO to entity.
    """
    if hasattr(entity_class, "from_dict"):
        return entity_class.from_dict(dto)  # type: ignore[attr-defined]

    return entity_class(**dto)


def to_dto_list(entities: List[Any]) -> List[Dict[str, Any]]:
    """Convert list of entities to list of DTOs."""
    return [to_dto(entity) for entity in entities]


def from_dto_list(
    dtos: List[Dict[str, Any]], entity_class: Type[TEntity]
) -> List[TEntity]:
    """Convert list of DTOs to list of entities."""
    return [from_dto(dto, entity_class) for dto in dtos]


# ============================================================
# Specialized Mapper Functions
# ============================================================


def layer_to_dto(entity: LayerEntity) -> Dict[str, Any]:
    """Convert LayerEntity with special handling."""
    result = to_dto(entity)

    # Add computed fields
    if hasattr(entity, "bounds"):
        result["has_bounds"] = entity.bounds is not None

    if hasattr(entity, "children"):
        result["child_count"] = len(entity.children) if entity.children else 0

    return result


def render_config_to_dto(entity: RenderConfigEntity) -> Dict[str, Any]:
    """Convert RenderConfigEntity with validation."""
    result = to_dto(entity)

    # Add validation status
    result["is_valid"] = _validate_config(result)

    return result


def _validate_config(config: Dict[str, Any]) -> bool:
    """Validate render configuration."""
    required = ["width", "height", "fps"]
    return all(key in config and config[key] is not None for key in required)
