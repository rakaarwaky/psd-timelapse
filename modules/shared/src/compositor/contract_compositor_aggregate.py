"""Composition aggregate contract matching FRD.md single-video orchestrator specifications."""

from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence
from pathlib import Path

from modules.shared.src.compositor.taxonomy_compositor_constant import DEFAULT_FPS, DEFAULT_HEIGHT, DEFAULT_WIDTH


class CompositorAggregate(ABC):
    """Aggregate contract interface for the single-video compositor orchestrator."""

    DEFAULT_OUTPUT_SIZE = (DEFAULT_WIDTH, DEFAULT_HEIGHT)
    DEFAULT_FRAME_RATE = DEFAULT_FPS

    @property
    @abstractmethod
    def active(self) -> bool:
        """Return whether one video pipeline is currently executing."""

    @abstractmethod
    def set_progress_callback(self, callback: Callable[[str, int, int, str], None]) -> None:
        """Register a progress callback for stage and frame events."""

    @abstractmethod
    def execute_one_video(
        self,
        request: object,
        extract_layers: Callable[[Path], object],
        build_canvas: Callable[[object, tuple[int, int]], object],
        prepare_interaction_ui: Callable[[object, object, int], object],
        prepare_photoshop_ui: Callable[[object, object, int], object],
        prepare_design_mockup: Callable[[object, object, object, int], Sequence[object]],
        project_frame: Callable[[object, object, object, Sequence[object], int], object],
        render_frame: Callable[[object], object],
        encode_frame: Callable[[object], None],
        finalize_encoding: Callable[[], None],
    ) -> None:
        """Execute one PSD video through the declared dependency stages."""


__all__ = ["CompositorAggregate"]
