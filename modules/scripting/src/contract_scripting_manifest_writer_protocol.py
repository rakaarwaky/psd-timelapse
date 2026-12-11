# PURPOSE: Manifest writer protocol — outbound interface for writing manifests/scripts.

from abc import ABC, abstractmethod

from modules.scripting.src.taxonomy_manifest_vo import ScriptingManifest
from modules.scripting.src.taxonomy_scripting_entity import TimelineEntity
from modules.scripting.src.taxonomy_scripting_vo import ManifestContextVO
from modules.shared.src.taxonomy_common_vo import FilePath, FrameRate
from modules.shared.src.taxonomy_path_vo import ManifestPathVO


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


__all__ = ["IManifestWriterProtocol"]
