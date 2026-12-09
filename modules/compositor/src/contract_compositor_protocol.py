"""Capability seam protocol for the Compositor feature.

AES402 moves every per-stage verb off the single-entry-point
``CompositorAggregate.execute`` and onto this named protocol, so the
concrete orchestrator can keep its dispatch arm delegating to one
interface instead of one method per verb.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable, Iterator
from pathlib import Path

from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CompositedSceneVO,
)
from modules.shared.src.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)


class ICompositorProtocol(ABC):
    """Per-stage verbs the Compositor aggregate dispatches onto."""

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
        """Register a progress callback for pipeline stage events."""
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


__all__ = ["ICompositorProtocol"]
