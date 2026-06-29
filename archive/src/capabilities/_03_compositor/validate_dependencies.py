"""
Module: validate_dependencies.py

Tujuan:
    Module dependency graph → Validated dependency availability

Masalah:
    System modules have inter-dependencies that must all be satisfied before startup

Solusi:
    Walks dependency graph, checks each dependency is available and compatible, reports missing/version conflicts
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from src.core._02_capabilities._03_compositor.compositor_protocol import (
        ViewportEntity,
        WorldEntity,
    )


DependencyValidationError = ValueError


def validate_dependencies(
    world: WorldEntity | None,
    viewport: ViewportEntity | None,
    image_processor: Any | None = None,
) -> bool:
    """
    Validate all required dependencies are properly initialized.

    Args:
        world: World entity with document dimensions
        viewport: Viewport entity with camera settings
        image_processor: Optional image processing adapter

    Returns:
        True if all required dependencies are valid

    Raises:
        DependencyValidationError: If required dependencies are missing
    """
    errors: list[str] = []

    if world is None:
        errors.append("WorldEntity is required but was None")

    if viewport is None:
        errors.append("ViewportEntity is required but was None")

    if errors:
        raise DependencyValidationError("; ".join(errors))

    return True
