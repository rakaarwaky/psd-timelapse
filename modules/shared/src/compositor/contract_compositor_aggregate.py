"""Public aggregate contract for the Compositor pipeline."""

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from pathlib import Path

from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import (
    CompositedSceneVO,
    SceneFrame,
)


class CompositorAggregate(ABC):
    """Aggregate interface for one sequential scene-graph generation run."""

    @property
    @abstractmethod
    def active(self) -> bool:
        """Return whether one video pipeline is currently executing."""
        ...

    @property
    @abstractmethod
    def stage(self) -> PipelineStage:
        """Return the active pipeline stage."""
        ...

    @abstractmethod
    def set_progress_callback(
        self, callback: Callable[[PipelineProgress], None]
    ) -> None:
        """Register a progress callback for stage and frame events."""
        ...

    @abstractmethod
    def cancel(self) -> None:
        """Request cancellation at the next safe sequential boundary."""
        ...

    @abstractmethod
    def prepare_scene(self, psd_path: Path, work_dir: Path) -> CompositedSceneVO:
        """Plan manifests and resolve the run-static scene description.

        Raises:
            RunReservationError: another video already holds this reservation.
        """
        ...

    @abstractmethod
    def iter_frames(self, scene: CompositedSceneVO) -> Iterator[SceneFrame]:
        """Yield immutable frame descriptors on demand in monotonic order.

        Holds the one-video run reservation for the lifetime of the generator
        and releases it when the stream is exhausted or closed.

        Raises:
            RunReservationError: another video already holds this reservation.
        """
        ...


__all__ = ["CompositorAggregate"]

