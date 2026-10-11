"""Protocol for resolving the static scene geometry of one compositor run."""

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_pipeline_state_vo import PsdToMp4Config
from modules.shared.src.compositor.taxonomy_compositor_preparation_vo import (
    CompositorManifestsVO,
    CompositorRunPathsVO,
    CompositorTimingVO,
    SceneLayoutVO,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import CompositedSceneVO


class ICompositorSceneAssemblyProtocol(ABC):
    """Resolve the run-static layout and assemble the scene it composites."""

    @abstractmethod
    def resolve_layout(
        self,
        paths: CompositorRunPathsVO,
        manifests: CompositorManifestsVO,
        config: PsdToMp4Config,
    ) -> SceneLayoutVO:
        """Resolve scene geometry, mappings, planes, and safe-zone transform.

        Raises:
            ValueError: the extracted layers cannot produce a usable scene space.
        """

    @abstractmethod
    def assemble_scene(
        self,
        paths: CompositorRunPathsVO,
        manifests: CompositorManifestsVO,
        timing: CompositorTimingVO,
        layout: SceneLayoutVO,
        config: PsdToMp4Config,
    ) -> CompositedSceneVO:
        """Persist the static planes and build the immutable scene value object.

        Raises:
            OSError: a static plane texture cannot be written.
            ValueError: the assembled scene timeline or output size is invalid.
        """


__all__ = ["ICompositorSceneAssemblyProtocol"]
