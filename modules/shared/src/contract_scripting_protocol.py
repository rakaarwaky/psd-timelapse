"""Capability seam protocol for the Scripting feature.

AES402 moves every per-stage verb off the single-entry-point
``ScriptingAggregate.execute`` and onto this named protocol, so the
concrete orchestrator keeps one dispatch arm that delegates to one
interface instead of one method per verb.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable, Mapping

from modules.shared.src.common.taxonomy_common_vo import Rect2D
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.taxonomy_scripting_entity import (
    TimelineEntity,
)
from modules.shared.src.taxonomy_scripting_vo import (
    LayerClassificationVO,
    LayerVO,
    PsdInfoVO,
    TimelineConfigVO,
)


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
        layer_bounds: Mapping[str, Rect2D],
        output_path: ManifestPathVO | None = None,
        psd_path: PsdFilePathVO | None = None,
        layer_names: Mapping[str, str] | None = None,
        layer_visibility: Mapping[str, bool] | None = None,
        layer_blend_modes: Mapping[str, str] | None = None,
        layer_mask_paths: Mapping[str, str | None] | None = None,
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


__all__ = ["IScriptingProtocol"]
