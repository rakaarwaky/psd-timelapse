"""Contract protocols for the Scripting feature.

One file per member: every protocol class the Scripting boundary publishes
lives here. ``IScriptingProtocol`` is the capability seam (AES402 moves every
per-stage verb off the single-entry-point ``ScriptingAggregate.execute`` onto
it, so the concrete orchestrator keeps one dispatch arm that delegates to one
interface instead of one method per verb); the remaining classes are the
per-capability seams the orchestrator injects.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable, Sequence

from modules.scripting.src.taxonomy_manifest_vo import ScriptingManifest
from modules.scripting.src.taxonomy_scripting_entity import TimelineEntity
from modules.scripting.src.taxonomy_scripting_vo import (
    ClassificationResult,
    LayerClassificationVO,
    LayerVO,
    ManifestContextVO,
    MotionAxis,
    PsdInfoVO,
    RevealStyleVO,
    TimelineConfigVO,
)
from modules.shared.src.taxonomy_common_vo import Duration, FilePath, FrameRate
from modules.shared.src.taxonomy_path_vo import ManifestPathVO, PsdFilePathVO


class ILayerClassifierProtocol(ABC):
    """Contract for extracting and classifying PSD layers (FR-002)."""

    @staticmethod
    @abstractmethod
    def classify_layer(layer: LayerVO) -> ClassificationResult:
        """Classify one PSD layer as static, brush, or drag."""
        ...

    @staticmethod
    @abstractmethod
    def resolve_source_direction(
        layer: LayerVO,
        axis: MotionAxis | str,
        previous: str | None,
    ) -> str:
        """Choose a stable semantic source direction for one artwork layer."""
        ...


class IPsdInputProtocol(ABC):
    """Protocol for the PSD operations required by the active Scripting agent."""

    @abstractmethod
    def validate_psd(self, file_path: PsdFilePathVO) -> None:
        """Validate one PSD path and raise an actionable error on failure."""
        ...

    @abstractmethod
    def get_psd_info(self, file_path: PsdFilePathVO) -> PsdInfoVO:
        """Return dimensions and layer count for one PSD."""
        ...

    @abstractmethod
    def load_psd_for_input(self, file_path: PsdFilePathVO) -> Sequence[LayerVO]:
        """Load ordered top-level layers for the active pipeline."""
        ...


class IManifestWriterProtocol(ABC):
    """Protocol for building and creating scripting manifest artifacts."""

    @abstractmethod
    def generate_manifest(
        self,
        timeline: TimelineEntity,
        context: ManifestContextVO,
        fps: FrameRate | None = None,
        psd_path: str | None = None,
    ) -> ScriptingManifest:
        """Build a scripting manifest from a timeline."""
        ...

    @abstractmethod
    def create_scripting_manifest(
        self,
        manifest: ScriptingManifest,
        output_path: FilePath | ManifestPathVO | str | None = None,
        psd_path: str | None = None,
    ) -> FilePath:
        """Create the scripting manifest file on disk and return its written path."""
        ...


class IScriptingProtocol(ABC):
    """Per-stage verbs the Scripting aggregate dispatches onto."""

    @abstractmethod
    def parse_psd(
        self, file_path: PsdFilePathVO, options: TimelineConfigVO | None = None
    ) -> list[LayerVO]:
        """Read ordered top-level layers from one PSD."""
        ...

    @abstractmethod
    def validate_psd(self, file_path: PsdFilePathVO) -> PsdInfoVO:
        """Validate one PSD and return its metadata."""
        ...

    @abstractmethod
    def classify_layers(self, layers: list[LayerVO]) -> list[LayerClassificationVO]:
        """Classify ordered layers deterministically."""
        ...

    @abstractmethod
    def generate_timeline(
        self, layers: list[LayerVO], config: TimelineConfigVO | None = None
    ) -> TimelineEntity:
        """Build one sequential timeline."""
        ...

    @abstractmethod
    def generate_manifest(
        self,
        timeline: TimelineEntity,
        context: ManifestContextVO,
        output_path: ManifestPathVO | None = None,
        psd_path: PsdFilePathVO | None = None,
    ) -> ManifestPathVO:
        """Serialize one timeline manifest."""
        ...

    @abstractmethod
    def orchestrate(
        self,
        file_path: PsdFilePathVO,
        options: TimelineConfigVO | None = None,
        output_path: ManifestPathVO | None = None,
        stage_progress: Callable[[str], None] | None = None,
    ) -> ManifestPathVO:
        """Run parse, validation, classification, timing, and manifest writing."""
        ...


class ITimelineCalculatorProtocol(ABC):
    """Contract for calculating sequential timing (FR-003)."""

    @staticmethod
    @abstractmethod
    def calculate_duration(reveal_style: RevealStyleVO) -> Duration:
        """Calculate the sequential reveal duration based on animation type."""
        ...

    @staticmethod
    @abstractmethod
    def calculate_clip_duration(reveal_style: RevealStyleVO) -> Duration:
        """Calculate the post-reveal silhouette clip duration internally."""
        ...


__all__ = [
    "ILayerClassifierProtocol",
    "IManifestWriterProtocol",
    "IPsdInputProtocol",
    "IScriptingProtocol",
    "ITimelineCalculatorProtocol",
]
