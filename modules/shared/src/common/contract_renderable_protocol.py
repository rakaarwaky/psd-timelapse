from abc import ABC, abstractmethod, abstractmethod
# PURPOSE: Renderable requirements and spec definitions



from .taxonomy_common_vo import (
    RenderableRequirements,
    CameraType,
    TimelineCapability,
)


class Renderable(ABC):
    """Protocol for objects that can be rendered into a video timeline.

    Any domain object that participates in the final render must be able to
    describe its resource needs (requirements), the camera movement it expects
    (camera type), and the timeline capability it relies on.
    """

    @abstractmethod
    def renderable_requirements(self) -> RenderableRequirements:
        """Return the resource requirements needed to render this object."""
        ...

    @abstractmethod
    def camera_type(self) -> CameraType:
        """Return the camera movement type used when rendering."""
        ...

    @abstractmethod
    def timeline_capability(self) -> TimelineCapability:
        """Return the timeline capability required for rendering."""
        ...


SpecRenderable = RenderableRequirements

__all__ = [
    "Renderable",
    "SpecRenderable",
    "RenderableRequirements",
    "CameraType",
    "TimelineCapability",
]
