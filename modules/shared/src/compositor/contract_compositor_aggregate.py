"""
Purpose: Composition facade — public API that combines multiple compositor protocols into a single entry point.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence

from ..common.taxonomy_base_event import MemoryMB
from ..common.taxonomy_common_vo import (
    BlendMode, EngineProgress, EngineState, FilePath, FrameRate, LayerCollectionVO, LayerId,
    PixelDimension, ResultBox, ScalarVO,
)
from ..scripting.taxonomy_scripting_config_vo import RenderConfig
from ..scripting.taxonomy_scripting_vo import SequencingStrategy
from ..animator.taxonomy_animator_domain_vo import RenderState, TimelineEntity
from ..scripting.taxonomy_scripting_world_entity import WorldEntity


class CompositorAggregate(ABC):
    """
    Role: The Visual Assembler
    Responsibility: Combines layers, applies blend modes, manages
    visual hierarchy, and produces the final composite image.
    """

    @abstractmethod
    def composite_layers(self, layer_ids: LayerCollectionVO) -> ResultBox:
        """Merge multiple layers into a single composite."""
        ...

    @abstractmethod
    def set_blend_mode(self, layer_id: LayerId, mode: BlendMode) -> ResultBox:
        """Apply a blend mode to a specific layer."""
        ...

    @abstractmethod
    def reorder_layer(self, layer_id: LayerId, new_index: ScalarVO) -> ResultBox:
        """Move a layer to a new position in the stack."""
        ...

    @abstractmethod
    def flatten(self) -> ResultBox:
        """Flatten all visible layers into a single output."""
        ...

    @abstractmethod
    def load_project(self, psd_path: FilePath) -> WorldEntity:
        """Load PSD project and return world entity."""
        ...

    @abstractmethod
    def generate_timeline(self, strategy: SequencingStrategy = SequencingStrategy.STAGGERED) -> TimelineEntity:
        """Generate animation timeline from loaded project."""
        ...

    @abstractmethod
    def compose_frame(
        self,
        states: Sequence[RenderState],
        frame_data: object,
        memory_limit_mb: MemoryMB = MemoryMB(value=1024),
    ) -> object:
        """Compose a single frame from render states."""
        ...

    @abstractmethod
    def compose_psd_content(self, *args: object, **kwargs: object) -> object:
        """Delegate PSD content composition."""
        ...

    @abstractmethod
    def run(self, config: RenderConfig) -> FilePath:
        """Execute render pipeline."""
        ...

    @abstractmethod
    def run_optimized(self, config: RenderConfig) -> FilePath:
        """Execute optimized render pipeline."""
        ...

    @abstractmethod
    def run_gpu(self, config: RenderConfig) -> FilePath:
        """Execute GPU render pipeline."""
        ...

    @abstractmethod
    def generate_video(
        self,
        psd_path: FilePath,
        output_path: FilePath = FilePath(value="./output.mp4"),
        resolution: PixelDimension = PixelDimension(width=1920, height=1080),
        fps: FrameRate = FrameRate(fps=30.0),
        strategy: SequencingStrategy = SequencingStrategy.STAGGERED,
        use_gpu: bool = False,
        progress_callback: Callable | None = None,
    ) -> FilePath:
        """High-level API: Generate video from PSD in one call."""
        ...

    @abstractmethod
    def reset(self) -> None:
        """Reset agent state."""
        ...

    @abstractmethod
    def wire(
        self,
        infra: object,
        capability_deps: object = None,
        viewport_composer: object | None = None,
        psd_content_composer: object | None = None,
        layer_retrieval_service: object | None = None,
    ) -> None:
        """Inject all capability dependencies via DI."""
        ...

    @abstractmethod
    def set_progress_callback(self, callback: Callable[[EngineProgress], None]) -> None:
        """Set progress callback for render events."""
        ...

    @property
    @abstractmethod
    def state(self) -> EngineState:
        """Current engine state."""
        ...

    @state.setter
    @abstractmethod
    def state(self, value: EngineState) -> None:
        ...

    @property
    @abstractmethod
    def world(self) -> WorldEntity | None:
        """Loaded world entity."""
        ...

    @world.setter
    @abstractmethod
    def world(self, value: WorldEntity | None) -> None:
        ...
