"""Contract for reading the Scripting manifest and writing Animator output."""

from abc import ABC, abstractmethod

from modules.shared.src.animator.taxonomy_animator_vo import AnimatorManifestVO
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_manifest_vo import ScriptingManifest


class IManifestWriterProtocol(ABC):
    """Protocol for Animator manifest persistence."""

    @staticmethod
    @abstractmethod
    def read_scripting_manifest(file_path: FilePath) -> ScriptingManifest:
        """Read one validated Scripting manifest."""
        ...

    @staticmethod
    @abstractmethod
    def create_animator_manifest(
        manifest: AnimatorManifestVO,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
        run_timestamp: str | None = None,
    ) -> FilePath:
        """Persist one Animator manifest."""
        ...


AnimatorIManifestWriterProtocol = IManifestWriterProtocol

__all__ = ["AnimatorIManifestWriterProtocol", "IManifestWriterProtocol"]
