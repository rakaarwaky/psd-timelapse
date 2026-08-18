"""Ports for backend-neutral 3D scene rendering."""

from typing import Protocol

from .taxonomy_scene_camera_vo import SceneFrame


class SceneRendererPort(Protocol):
    """Render independent scene layers through one camera projection."""

    def render(self, scene: SceneFrame) -> object:
        """Return one RGBA frame for the supplied scene."""
        ...


__all__ = ["SceneRendererPort"]
