# PURPOSE: Port for serializing and persisting animator manifests to disk.

from abc import ABC, abstractmethod
from typing import Optional

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.animator.taxonomy_animator_manifest_vo import AnimatorManifestVO


class AnimatorManifestWriterPort(ABC):
    """Outbound port interface for serializing and saving animator manifests to disk."""

    @abstractmethod
    def save_manifest(
        self, manifest: AnimatorManifestVO, output_path: Optional[FilePath] = None
    ) -> FilePath:
        """Serialize and save animator manifest to output_path or default system path."""
        ...
