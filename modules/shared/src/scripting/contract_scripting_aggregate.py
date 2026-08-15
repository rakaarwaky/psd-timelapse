from abc import ABC, abstractmethod
# PURPOSE: Aggregate facade contract for all scripting operations.

from typing import List, Optional

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    LayerClassificationVO,
    ManifestPathVO,
    PsdFilePathVO,
    PsdInfoVO,
    TimelineConfigVO,
)
from modules.shared.src.scripting.taxonomy_scripting_timeline_vo import TimelineEntity


class ScriptingAggregate(ABC):
    """Aggregate facade for scripting pipeline.

    Pipeline: parse_psd → validate_psd → classify_layers → generate_timeline → generate_manifest
    """

    @abstractmethod
    def parse_psd(
        self, _file_path: PsdFilePathVO, _options: Optional[TimelineConfigVO] = None
    ) -> List[VisualLayer]:
        """Step 1: Load PSD and return visual layers."""
        ...

    @abstractmethod
    def validate_psd(self, _file_path: PsdFilePathVO) -> PsdInfoVO:
        """Step 2: Validate PSD structure and return info."""
        ...

    @abstractmethod
    def classify_layers(
        self, _layers: List[VisualLayer]
    ) -> List[LayerClassificationVO]:
        """Step 3: Classify PSD layers for animation potential."""
        ...

    @abstractmethod
    def generate_timeline(
        self, _layers: List[VisualLayer], _config: Optional[TimelineConfigVO] = None
    ) -> TimelineEntity:
        """Step 4: Generate a timeline from classified layers."""
        ...

    @abstractmethod
    def generate_manifest(
        self, _timeline: TimelineEntity, _output_path: Optional[ManifestPathVO] = None
    ) -> ManifestPathVO:
        """Step 5: Save scripting manifest to disk."""
        ...

    @abstractmethod
    def orchestrate(
        self, _file_path: PsdFilePathVO, _options: Optional[TimelineConfigVO] = None
    ) -> ManifestPathVO:
        """Run the full pipeline: parse → validate → classify → timeline → manifest."""
        ...
