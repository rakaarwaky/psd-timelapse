"""Protocol for planning the manifests one compositor run is built from."""

from abc import ABC, abstractmethod
from pathlib import Path

from modules.shared.src.compositor.taxonomy_compositor_preparation_vo import (
    CompositorManifestsVO,
    CompositorRunPathsVO,
    CompositorTimingVO,
)


class ICompositorRunPlanningProtocol(ABC):
    """Reserve the run work layout and validate the manifests it generates."""

    @abstractmethod
    def reserve_run_paths(
        self, source_path: Path, work_dir: Path
    ) -> CompositorRunPathsVO:
        """Create the run's work folders and return every path it writes.

        Raises:
            OSError: the work directory cannot be created.
        """

    @abstractmethod
    def read_generated_manifests(
        self, paths: CompositorRunPathsVO
    ) -> CompositorManifestsVO:
        """Read both manifests and reject incompatible layer structures.

        Raises:
            FileNotFoundError: a planned manifest was never written.
            ValueError: a manifest is not valid JSON.
            TypeError: the manifest layer structures are incompatible.
            KeyError: the animator manifest declares no frame count or FPS.
        """

    @abstractmethod
    def archive_generated_manifests(self, paths: CompositorRunPathsVO) -> None:
        """Copy both generated manifests into this run's archive folder."""

    @abstractmethod
    def validate_frame_timing(
        self, manifests: CompositorManifestsVO
    ) -> CompositorTimingVO:
        """Accept only a positive declared frame count and frame rate.

        Raises:
            ValueError: the declared timeline is not a positive frame count and
                frame rate.
        """


__all__ = ["ICompositorRunPlanningProtocol"]
