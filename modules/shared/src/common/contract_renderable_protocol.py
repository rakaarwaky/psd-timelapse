# PURPOSE: Renderable requirements and spec definitions

from typing import Protocol, runtime_checkable

from .taxonomy_common_vo import (
    RenderableRequirements,
    CameraType,
    TimelineCapability,
)


@runtime_checkable
class Renderable(Protocol):
    """Protocol for objects that can be rendered into a video timeline.

    Any domain object that participates in the final render must be able to
    describe its resource needs (requirements), the camera movement it expects
    (camera type), and the timeline capability it relies on.
    """

    def renderable_requirements(self) -> RenderableRequirements:
        """Return the resource requirements needed to render this object."""
        ...

    def camera_type(self) -> CameraType:
        """Return the camera movement type used when rendering."""
        ...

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
