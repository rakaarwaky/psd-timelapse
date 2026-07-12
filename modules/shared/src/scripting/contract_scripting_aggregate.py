from abc import ABC, abstractmethod
# PURPOSE: Aggregate facade contract for all scripting operations.

from typing import List, Optional

from modules.shared.src.compositor.taxonomy_compositor_layer_entity import VisualLayer
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import (
    LayerClassificationVO,
    ManifestPathVO,
    PsdFilePathVO,
    PsdInfoVO,
    ProjectKeyVO,
    TimelineConfigVO,
)
from modules.shared.src.scripting.taxonomy_scripting_shared_vo import Timeline


class ScriptingAggregate(ABC):
    """Aggregate facade combining all scripting operations."""

    @abstractmethod
    def parse_psd(
        self, _file_path: PsdFilePathVO, _options: Optional[TimelineConfigVO] = None
    ) -> List[VisualLayer]:
        """Parse a PSD file and produce a list of layers."""
        ...

    @abstractmethod
    def classify_layers(
        self, _layers: List[VisualLayer]
    ) -> List[LayerClassificationVO]:
        """Classify PSD layers for animation potential."""
        ...

    @abstractmethod
    def plan_narrative(
        self, _layers: List[VisualLayer], _project_key: ProjectKeyVO = ProjectKeyVO("PSDTL")
    ) -> object:
        """Build a design narrative from layer information."""
        ...

    @abstractmethod
    def generate_timeline(
        self, _layers: List[VisualLayer], _config: Optional[TimelineConfigVO] = None
    ) -> Timeline:
        """Generate a timeline from classified layers."""
        ...

    @abstractmethod
    def generate_manifest(
        self, _timeline: Timeline, _output_path: Optional[ManifestPathVO] = None
    ) -> ManifestPathVO:
        """Generate a render manifest from a timeline."""
        ...

    @abstractmethod
    def validate_psd(self, _file_path: PsdFilePathVO) -> PsdInfoVO:
        """Validate PSD structure and return validation results."""
        ...
