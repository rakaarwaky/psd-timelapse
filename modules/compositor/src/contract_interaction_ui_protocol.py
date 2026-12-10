"""Interaction UI protocol for cursor and brush overlay generation."""

from abc import ABC, abstractmethod

from modules.compositor.src.taxonomy_compositor_vo import (
    InteractionFrameContext,
)
from modules.renderer.src.taxonomy_renderer_vo import InteractionSpriteVO


class IInteractionUIProtocol(ABC):
    @abstractmethod
    def generate_interaction_ui(
        self,
        context: InteractionFrameContext,
        frame_index: int,
    ) -> InteractionSpriteVO:
        """Resolve the cursor/brush sprites and their projected positions."""


__all__ = ["IInteractionUIProtocol"]
