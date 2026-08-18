"""
Purpose: Protocol for writing animator manifest.
"""
from abc import ABC, abstractmethod
from typing import Optional

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest
from modules.shared.src.animator.taxonomy_animator_vo import AnimatorManifestVO

class ManifestWriterProtocol(ABC):
    """Protocol for preserving and writing manifests."""

    @staticmethod
    @abstractmethod
    def read_scripting_manifest(file_path: FilePath) -> CompositorManifest:
        ...

    @staticmethod
    @abstractmethod
    def save_manifest(
        manifest: AnimatorManifestVO,
        output_path: Optional[FilePath] = None,
        psd_path: Optional[str] = None,
    ) -> FilePath:
        ...
