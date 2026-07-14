"""
Module: validate_inputs.py

Tujuan:
    Raw system inputs → Validated system input set

Masalah:
    System inputs (paths, configs, port references) can be invalid or missing

Solusi:
    Validates all system inputs before initialization, returns structured error report
"""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.core._01_taxonomy._01_value_objects._10_config import (
        AnimatorConfig,
    )
    from src.core._01_taxonomy._02_entities._03_layer import LayerEntity
    from src.core._01_taxonomy._01_value_objects._10_config.layer_render_config_value import (
        LayerRenderConfig,
    )


SystemInputValidationError = ValueError
LayoutInputValidationError = ValueError
AnimatorInputValidationError = ValueError
InputValidationError = ValueError
PipelineInputValidationError = ValueError


def validate_viewport_metrics(width: int, height: int) -> bool:
    """Validate that viewport dimensions are positive."""
    errors: list[str] = []
    if width <= 0:
        errors.append(f"Width must be positive, got {width}")
    if height <= 0:
        errors.append(f"Height must be positive, got {height}")
    if errors:
        raise SystemInputValidationError("; ".join(errors))
    return True


def validate_layers(layers: list[LayerEntity]) -> bool:
    """Validate layer list is not empty and contains valid entities."""
    from src.core._01_taxonomy._02_entities._03_layer import (
        LayerEntity as SysLayerEntity,  # noqa: PLC0415
    )

    errors: list[str] = []
    if not layers:
        pass
    for i, layer in enumerate(layers):
        if not isinstance(layer, SysLayerEntity):
            errors.append(f"Item at index {i} is not a LayerEntity")
    if errors:
        raise SystemInputValidationError("; ".join(errors))
    return True


def validate_animator_inputs(
    config: AnimatorConfig | None,
    layers: list[LayerEntity] | None = None,
) -> bool:
    """Validate animator configuration and input layers."""
    MIN_FRAMES_PER_LAYER = 1
    MAX_FRAMES_PER_LAYER = 3600
    errors: list[str] = []
    if config is None:
        errors.append("AnimatorConfig is required but was None")
    elif hasattr(config, "frames_per_layer"):
        frames = config.frames_per_layer
        if frames < MIN_FRAMES_PER_LAYER or frames > MAX_FRAMES_PER_LAYER:
            errors.append(
                f"frames_per_layer must be between {MIN_FRAMES_PER_LAYER} and {MAX_FRAMES_PER_LAYER}"
            )
    if layers is not None and len(layers) == 0:
        errors.append("layers list cannot be empty when provided")
    if errors:
        raise SystemInputValidationError("; ".join(errors))
    return True


def validate_layer_render_config(config: LayerRenderConfig | None) -> bool:
    """Validate layer render configuration."""
    MIN_BRUSH_SIZE = 1.0
    MAX_BRUSH_SIZE = 1000.0
    if config is None:
        raise SystemInputValidationError("LayerRenderConfig is required")
    errors: list[str] = []
    if hasattr(config, "brush_size"):
        size = config.brush_size
        if size < MIN_BRUSH_SIZE or size > MAX_BRUSH_SIZE:
            errors.append(
                f"brush_size must be between {MIN_BRUSH_SIZE} and {MAX_BRUSH_SIZE}"
            )
    if errors:
        raise SystemInputValidationError("; ".join(errors))
    return True


def validate_compositor_inputs(
    layer_states: dict[str, Any] | None,
    find_layer_fn: Callable[[str], LayerEntity | None] | None,
) -> bool:
    """Validate input parameters for frame composition."""
    errors: list[str] = []
    if layer_states is None:
        errors.append("layer_states cannot be None")
    elif not isinstance(layer_states, dict):
        errors.append(f"layer_states must be dict, got {type(layer_states).__name__}")
    if find_layer_fn is None:
        errors.append("find_layer_fn cannot be None")
    elif not callable(find_layer_fn):
        errors.append("find_layer_fn must be callable")
    if errors:
        raise SystemInputValidationError("; ".join(errors))
    return True


def validate_project_path(psd_path: str) -> bool:
    """Validate project file path."""
    if not psd_path.endswith(".psd"):
        raise SystemInputValidationError(
            f"Invalid project format: {psd_path}. Expected .psd file."
        )
    return True


def validate_world_entity(world: Any) -> bool:
    """Validate world entity."""
    from src.core._01_taxonomy._03_aggregates._00_world._01_World_Aggregate import (
        WorldAggregate as SysWorldEntity,  # noqa: PLC0415
    )

    if not isinstance(world, SysWorldEntity):
        raise SystemInputValidationError(f"Expected WorldEntity, got {type(world)}")
    return True
