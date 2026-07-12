# PURPOSE: Manifest writer port — outbound interface for writing manifests/scripts.

from abc import ABC, abstractmethod
from typing import Dict, List, Optional
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest, ProjectManifest
from modules.shared.src.scripting.taxonomy_scripting_timeline_vo import TimelineEntity
from modules.shared.src.scripting.taxonomy_scripting_vo import DesignNarrative, SequencePlan
from modules.shared.src.scripting.taxonomy_scripting_document_entity import LayerEntity


class ManifestWriterPort(ABC):
    """Port for persisting compositor manifests and scripts to disk."""

    @abstractmethod
    def generate_manifest(
        self, timeline: TimelineEntity, fps: int, layer_names: Optional[Dict[str, str]] = None
    ) -> CompositorManifest:
        """Generate a compositor manifest from a timeline."""
        ...

    @abstractmethod
    def save_manifest(self, manifest: CompositorManifest, output_path: str) -> str:
        """Persist a compositor manifest to disk and return the written path."""
        ...

    @abstractmethod
    def generate_python_script(self, timeline: TimelineEntity) -> str:
        """Generate Python script representing the timeline."""
        ...

    @abstractmethod
    def save_script(self, script_content: str, output_path: str) -> str:
        """Persist generated script content to disk and return the written path."""
        ...

    @abstractmethod
    def build_project_manifest(
        self,
        narrative: DesignNarrative,
        layers: List[LayerEntity],
        plan: Optional[SequencePlan] = None,
    ) -> ProjectManifest:
        """Build a project manifest from narrative and layer metadata."""
        ...
