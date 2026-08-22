# PURPOSE: Manifest writer protocol — outbound interface for writing manifests/scripts.

from abc import ABC, abstractmethod
from collections.abc import Mapping

from modules.shared.src.common.taxonomy_common_vo import FilePath, FrameRate, Rect2D
from modules.shared.src.common.taxonomy_manifest_vo import CompositorManifest
from modules.shared.src.common.taxonomy_path_vo import ManifestPathVO
from modules.shared.src.scripting.taxonomy_scripting_entity import TimelineEntity
from modules.shared.src.scripting.taxonomy_scripting_vo import LayerNameMapVO


class ManifestWriterProtocol(ABC):
    """Protocol for persisting compositor manifests to disk."""

    @abstractmethod
    def generate_manifest(
        self,
        timeline: TimelineEntity,
        layer_bounds: Mapping[str, Rect2D],
        fps: FrameRate | None = None,
        layer_names: Mapping[str, str] | LayerNameMapVO | None = None,
        psd_path: str | None = None,
        layer_visibility: Mapping[str, bool] | None = None,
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
