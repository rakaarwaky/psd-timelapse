"""Aggregate contract for the production Scripting pipeline."""

from abc import ABC, abstractmethod

from modules.shared.src.common.taxonomy_layer_vo import LayerVO
from modules.shared.src.scripting.taxonomy_scripting_entity import TimelineEntity
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    LayerClassificationVO,
    ManifestPathVO,
    PsdFilePathVO,
    PsdInfoVO,
    TimelineConfigVO,
)


class ScriptingAggregate(ABC):
    """Public aggregate boundary implemented by the Scripting agent."""

    @abstractmethod
    def parse_psd(
        self, file_path: PsdFilePathVO, options: TimelineConfigVO | None = None
    ) -> list[LayerVO]:
        """Read ordered top-level layers from one PSD."""
        raise NotImplementedError

    @abstractmethod
    def validate_psd(self, file_path: PsdFilePathVO) -> PsdInfoVO:
        """Validate one PSD and return its metadata."""
        raise NotImplementedError

    @abstractmethod
    def classify_layers(self, layers: list[LayerVO]) -> list[LayerClassificationVO]:
        """Classify ordered layers deterministically."""
        raise NotImplementedError

    @abstractmethod
    def generate_timeline(
        self, layers: list[LayerVO], config: TimelineConfigVO | None = None
    ) -> TimelineEntity:
        """Build one sequential timeline."""
        raise NotImplementedError

    @abstractmethod
    def generate_manifest(
        self,
        timeline: TimelineEntity,
        output_path: ManifestPathVO | None = None,
        psd_path: PsdFilePathVO | None = None,
        layer_names: dict[str, str] | None = None,
    ) -> ManifestPathVO:
        """Serialize one timeline manifest."""
        raise NotImplementedError

    @abstractmethod
    def orchestrate(
        self,
        file_path: PsdFilePathVO,
        options: TimelineConfigVO | None = None,
        output_path: ManifestPathVO | None = None,
    ) -> ManifestPathVO:
        """Run parse, validation, classification, timing, and manifest writing."""
        raise NotImplementedError


IScriptingAggregate = ScriptingAggregate
