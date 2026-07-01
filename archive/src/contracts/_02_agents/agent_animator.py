"""
Module: agent_animator.py

Tujuan:
    Menetapkan tanggung jawab modul `_05_contracts/_02_agents/agent_animator` sebagai bagian taxonomy pada area `_05_contracts/_02_agents`.

Masalah:
    Tanpa batas eksplisit, definisi di `_05_contracts/_02_agents/agent_animator` berisiko tumpang tindih dengan modul taxonomy lain dalam area `_05_contracts/_02_agents`.

Solusi:
    Mendefinisikan `Animator` sebagai sumber kebenaran tunggal untuk path `src/core/_01_taxonomy/_05_contracts/_02_agents/agent_animator.py`, dengan kontrak yang terisolasi dari modul lain.
"""

from typing import Protocol, runtime_checkable, Any
from abc import abstractmethod


@runtime_checkable
class Animator(Protocol):
    """
    Role: The Motion Director
    Responsibility: Orchestrates movement, easing, keyframes, and
    temporal interpolation across the animation timeline.
    """

    @abstractmethod
    def create_animator(self, *args, **kwargs) -> Any:
        """Factory: Create an animator entity."""
        ...

    @abstractmethod
    def create_animation_path(self, *args, **kwargs) -> Any:
        """Factory: Create an animation path."""
        ...

    @abstractmethod
    def create_brush_tool_for_layer(self, *args, **kwargs) -> Any:
        """Factory: Create a brush tool for a specific layer."""
        ...

    @abstractmethod
    def generate_reveal_mask(self, *args, **kwargs) -> Any:
        """Generate a reveal mask for an animation sequence."""
        ...

    @abstractmethod
    def apply_animation(self, layer: Any, action: Any, progress: float) -> Any:
        """Apply animation action to a layer to generate its RenderState at a given progress."""
        ...

    @abstractmethod
    def calculate_timeline(
        self, plan: Any, world_id: Any, validate_causality: bool = True
    ) -> Any:
        """Transform an AnimationPlan into a TimelineAggregate."""
        ...
