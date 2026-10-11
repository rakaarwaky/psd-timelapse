"""Protocol for composing one ordered scene-frame descriptor."""

from abc import ABC, abstractmethod

from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CompositedSceneVO,
    SceneFrame,
)


class ICompositorFrameCompositionProtocol(ABC):
    """Build the plane stack that one frame of a composited scene carries."""

    @abstractmethod
    def build_scene_frame(
        self,
        scene: CompositedSceneVO,
        frame_index: int,
    ) -> SceneFrame:
        """Compose the ordered plane stack for one frame descriptor.

        Raises:
            ValueError: a scene field needed to place a plane is unusable.
        """


__all__ = ["ICompositorFrameCompositionProtocol"]
