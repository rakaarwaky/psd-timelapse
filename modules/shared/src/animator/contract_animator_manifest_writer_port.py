# PURPOSE: Port for serializing and persisting animator manifests to disk.

from abc import ABC, abstractmethod
from typing import Optional

from modules.shared.src.common.taxonomy_common_vo import FilePath
from ..common.taxonomy_xdg_paths_vo import XDGPaths
from modules.shared.src.animator.taxonomy_animator_manifest_vo import AnimatorManifestVO
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest


class AnimatorManifestWriterPort(ABC):
    """Outbound port interface for serializing and saving animator manifests to disk."""

    @abstractmethod
    def generate_manifest(
        self, scripting_manifest: CompositorManifest
    ) -> AnimatorManifestVO:
        """Generate animator manifest from scripting manifest."""
        ...

    @abstractmethod
    def save_manifest(
        self,
        manifest: AnimatorManifestVO,
        output_path: Optional[FilePath] = None,
        psd_path: Optional[str] = None,
    ) -> FilePath:
        """Serialize and save animator manifest to output_path or default system path."""
        ...
