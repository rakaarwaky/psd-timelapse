"""Contract protocols for the Animator feature.

One file per member: every protocol class the Animator boundary publishes
lives here. ``IAnimatorProtocol`` is the capability seam (AES402 moves every
per-stage verb off the single-entry-point ``AnimatorAggregate.execute`` onto
it, so the concrete orchestrator keeps its dispatch arm delegating to one
interface instead of one method per verb); the remaining classes are the
per-capability seams the orchestrator injects.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable

from modules.animator.src.taxonomy_animator_vo import (
    AnimatorManifestVO,
    BrushKeyframeVO,
    DragKeyframeVO,
    FrameRangeVO,
    MotionKeyframeVO,
    SourceDirectionVO,
)
from modules.scripting.src.taxonomy_manifest_vo import ScriptingManifest
from modules.shared.src.taxonomy_common_vo import FilePath, Rect2D


class IAnimateBrushProtocol(ABC):
    """Generate brush reveal progress and motion data for one layer."""

    @staticmethod
    @abstractmethod
    def generate_brush_path(
        layer_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> tuple[list[MotionKeyframeVO], list[BrushKeyframeVO]]:
        """Sweep along the layer's longest axis with monotonic pressure."""
        ...


class IDragPathGeneratorProtocol(ABC):
    """Generate motion and drag keyframes for one animated layer."""

    @staticmethod
    @abstractmethod
    def generate_drag_path(
        source_direction: SourceDirectionVO,
        target_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> tuple[list[MotionKeyframeVO], list[DragKeyframeVO]]:
        """Move from the selected source edge to the PSD-native target bounds."""
        ...


class IManifestWriterProtocol(ABC):
    """Protocol for Animator manifest persistence."""

    @staticmethod
    @abstractmethod
    def read_scripting_manifest(file_path: FilePath) -> ScriptingManifest:
        """Read one validated Scripting manifest."""
        ...

    @staticmethod
    @abstractmethod
    def create_animator_manifest(
        manifest: AnimatorManifestVO,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
        run_timestamp: str | None = None,
    ) -> FilePath:
        """Persist one Animator manifest."""
        ...


AnimatorManifestWriterProtocol = IManifestWriterProtocol


class IAnimatorProtocol(ABC):
    """Per-stage verbs the Animator aggregate dispatches onto."""

    @abstractmethod
    def read_manifest(self, file_path: FilePath) -> ScriptingManifest:
        """Read the upstream Scripting manifest."""
        ...

    @abstractmethod
    def calculate_timeline(
        self,
        manifest: ScriptingManifest,
        progress_callback: Callable[[int, int, str], None] | None = None,
    ) -> AnimatorManifestVO:
        """Generate deterministic Animator keyframes from one manifest."""
        ...

    @abstractmethod
    def write_manifest(
        self,
        animator_manifest: AnimatorManifestVO,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
    ) -> FilePath:
        """Persist the Animator manifest for Compositor consumption."""
        ...

    @abstractmethod
    def orchestrate(
        self,
        manifest_path: FilePath,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
        progress_callback: Callable[[int, int, str], None] | None = None,
    ) -> FilePath:
        """Run read, calculate, and write in order."""
        ...


__all__ = [
    "AnimatorManifestWriterProtocol",
    "IAnimateBrushProtocol",
    "IAnimatorProtocol",
    "IDragPathGeneratorProtocol",
    "IManifestWriterProtocol",
]
