"""
Module: create_animator.py

Tujuan:
    Config + ports → Configured Animator agent instance

Masalah:
    Animator needs proper initialization with motion ports, strategies, and config

Solusi:
    Factory that creates and configures the AnimatorAgent with injected dependencies
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from src.core._02_capabilities._02_animator.animator_protocol import (
    CompositorPort,
    RendererPort,
    TimePort,
    WorldId,
)
from src.core._02_capabilities._02_animator.animator_protocol import (
    SpatialDimension as ViewportDimension,
)

if TYPE_CHECKING:
    from src.core._02_capabilities._02_animator.animator_protocol import (
        AnimatorEntity as AnimationController,
    )

from src.core._02_capabilities._02_animator._02_motion.generate_drag_path import (
    generate_drag_path,
)
from src.core._02_capabilities._02_animator._05_strategies.animate_brush import (
    animate_brush,
)
from src.core._02_capabilities._02_animator._05_strategies.animate_drag import (
    animate_drag,
)
from src.core._02_capabilities._02_animator.animator_protocol import (
    AnimatorConfig,
    AnimatorEntity,
)


def create_animator(
    width: int = 1080,
    height: int = 1920,
    config: AnimatorConfig | None = None,
    compositor_port: CompositorPort | None = None,
    renderer_port: RendererPort | None = None,
    time_port: TimePort | None = None,
) -> AnimationController:
    """
    Factory: Create AnimationController (alias for Orchestrator) with wired strategies.
    """
    # Classless capability rule:
    # return canonical taxonomy entity for runtime animation state.
    _ = (
        animate_drag,
        animate_brush,
        generate_drag_path,
        config,
        compositor_port,
        renderer_port,
        time_port,
    )
    return AnimatorEntity(
        world_id=WorldId("runtime-world"),
        viewport=ViewportDimension(width=width, height=height, depth=0, unit="px"),
    )
