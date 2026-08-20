"""Aggregate contract for the Animator pipeline."""

from abc import ABC, abstractmethod

from modules.shared.src.animator.taxonomy_animator_vo import AnimatorManifestVO
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_manifest_vo import CompositorManifest


class AnimatorAggregate(ABC):
    """Public aggregate boundary for Scripting-to-Animator transformation."""

    @abstractmethod
    def read_manifest(self, file_path: FilePath) -> CompositorManifest:
        """Read the upstream Scripting manifest."""
        ...

    @abstractmethod
    def calculate_timeline(self, manifest: CompositorManifest) -> AnimatorManifestVO:
        """Generate deterministic Animator keyframes from one manifest."""
        ...

    @abstractmethod
    def write_manifest(
        self,
        animator_manifest: AnimatorManifestVO,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
    ) -> FilePath:
        """Persist the Animator manifest for Compositor consumption."""
        ...

    @abstractmethod
    def orchestrate(
        self,
        manifest_path: FilePath,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
    ) -> FilePath:
        """Run read, calculate, and write in order."""
        ...
