"""Interaction UI protocol for cursor and brush overlay generation."""

from abc import ABC, abstractmethod
from pathlib import Path

from modules.shared.src.compositor.taxonomy_compositor_vo import (
    InteractionFrameContext,
)


class IInteractionUIProtocol(ABC):
    @abstractmethod
    def generate_interaction_ui(
        self,
        context: InteractionFrameContext,
        frame_index: int,
    ) -> Path:
        """Render one transparent cursor/brush overlay into ``context.texture_dir``."""


__all__ = ["IInteractionUIProtocol"]
