# PURPOSE: Protocol for manifest generation capabilities.
# OutputPipeline and any other capability that produces compositor or
# project manifests must implement this protocol.

from abc import ABC, abstractmethod
from typing import Dict, Optional

from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import (
    CompositorManifest,
    ProjectManifest,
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
        fps: float,
        layer_names: Optional[Dict[str, str]],
    ) -> CompositorManifest:
        """Generate a compositor manifest from a timeline."""
        ...

    @staticmethod
    @abstractmethod
    def save_manifest(manifest: CompositorManifest, output_path: str) -> str:
        """Persist a compositor manifest to disk and return the written path."""
        ...

    @staticmethod
    @abstractmethod
    def build_project_manifest(
        narrative: DesignNarrative,
        layers: list,
        plan: Optional[object],
    ) -> ProjectManifest:
        """Enrich a project manifest from narrative and layer data."""
        ...
