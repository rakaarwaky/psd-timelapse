# PURPOSE: Protocol for manifest generation capabilities.
# OutputPipeline and any other capability that produces compositor or
# project manifests must implement this protocol.

from abc import ABC, abstractmethod
from collections.abc import MutableMapping, Sequence
from typing import Optional

from modules.shared.src.common.taxonomy_common_vo import FrameRate, MessageVO
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import (
    CompositorManifest,
    ProjectManifest,
    LayerManifest,
)
from modules.shared.src.scripting.taxonomy_scripting_timeline_vo import TimelineEntity
from modules.shared.src.scripting.taxonomy_scripting_vo import DesignNarrative


class ManifestGeneratorProtocol(ABC):
    """Protocol for manifest generation capabilities.

    Defines the contract for generating and persisting compositor
    manifests and project manifests from timeline and narrative data.
    """

    @staticmethod
    @abstractmethod
    def generate_manifest(
        timeline: TimelineEntity,
        fps: FrameRate,
        layer_names: Optional[MutableMapping[str, str]],
    ) -> CompositorManifest:
        """Generate a compositor manifest from a timeline."""
        ...

    @staticmethod
    @abstractmethod
    def save_manifest(manifest: CompositorManifest, output_path: MessageVO) -> MessageVO:
        """Persist a compositor manifest to disk and return the written path."""
        ...

    @staticmethod
    @abstractmethod
    def build_project_manifest(
        narrative: DesignNarrative,
        layers: Sequence[LayerManifest],
        plan: Optional[MutableMapping[str, object]],
    ) -> ProjectManifest:
        """Enrich a project manifest from narrative and layer data."""
        ...
