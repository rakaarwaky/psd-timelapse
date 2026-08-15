# PURPOSE: Manifest writer port — outbound interface for writing manifests/scripts.

from abc import ABC, abstractmethod
from collections.abc import Mapping

from modules.shared.src.common.taxonomy_common_vo import FilePath, FrameRate
from modules.shared.src.scripting.taxonomy_scripting_document_vo import LayerNameMapVO
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest, ProjectManifest
from modules.shared.src.scripting.taxonomy_scripting_psd_vo import ManifestPathVO
from modules.shared.src.scripting.taxonomy_scripting_timeline_vo import TimelineEntity
from modules.shared.src.scripting.taxonomy_scripting_vo import DesignNarrative, SequencePlan
from modules.shared.src.scripting.taxonomy_scripting_document_entity import LayerEntity


class ManifestWriterPort(ABC):
    """Port for persisting compositor manifests to disk."""

    @abstractmethod
    def generate_manifest(
        self,
        timeline: TimelineEntity,
        fps: FrameRate | None = None,
        layer_names: Mapping[str, str] | LayerNameMapVO | None = None,
        psd_path: str | None = None,
    ) -> CompositorManifest:
        """Generate a compositor manifest from a timeline."""
        ...

    @abstractmethod
    def save_manifest(
        self,
        manifest: CompositorManifest,
        output_path: FilePath | ManifestPathVO | str | None = None,
        psd_path: str | None = None,
    ) -> FilePath:
        """Persist a compositor manifest to disk and return the written path."""
        ...

    @abstractmethod
    def build_project_manifest(
        self,
        narrative: DesignNarrative,
        layers: list[LayerEntity],
        plan: SequencePlan | None = None,
    ) -> ProjectManifest:
        """Build a project manifest from narrative and layer metadata."""
        ...
