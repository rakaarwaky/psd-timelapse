# PURPOSE: Manifest writer protocol — outbound interface for writing manifests/scripts.

from abc import ABC, abstractmethod
from collections.abc import Mapping

from modules.shared.src.common.taxonomy_common_vo import FilePath, FrameRate, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import ScriptingManifest
from modules.shared.src.common.taxonomy_path_vo import ManifestPathVO
from modules.shared.src.taxonomy_scripting_entity import TimelineEntity
from modules.shared.src.taxonomy_scripting_vo import LayerNameMapVO


class IManifestWriterProtocol(ABC):
    """Protocol for building and creating scripting manifest artifacts."""

    @abstractmethod
    def generate_manifest(
        self,
        timeline: TimelineEntity,
        layer_bounds: Mapping[str, Rect2D],
        fps: FrameRate | None = None,
        layer_names: Mapping[str, str] | LayerNameMapVO | None = None,
        psd_path: str | None = None,
        layer_visibility: Mapping[str, bool] | None = None,
        layer_blend_modes: Mapping[str, str] | None = None,
        layer_mask_paths: Mapping[str, str | None] | None = None,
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


ScriptingManifestWriterProtocol = IManifestWriterProtocol

__all__ = ["IManifestWriterProtocol", "ScriptingManifestWriterProtocol"]
