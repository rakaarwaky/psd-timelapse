"""
Module: context_render.py

Tujuan:
    Menyediakan render context untuk skenario drag-and-drop: canvas size, fps, dan rendering mode.

Masalah:
    Context yang tidak consistent across test menyebabkan hasil render berbeda untuk input yang sama.

Solusi:
    Mendefinisikan satu canonical render context yang digunakan seluruh test drag-and-drop.
"""

from dataclasses import dataclass

from tests._00_foundation.domain_imports import (
    AnimatorAgent,
    FrameCompositor,
    TimelineEntity,
)
from tests._00_foundation.mock_layer_factory import MockGrid
from tests._00_foundation.mock_renderer_factory import MockRenderer


@dataclass
class RenderContext:
    """Context object for the render loop to reduce argument count."""

    timeline: TimelineEntity
    animator: AnimatorAgent
    compositor: FrameCompositor
    layers: list[MockGrid]
    renderer: MockRenderer
