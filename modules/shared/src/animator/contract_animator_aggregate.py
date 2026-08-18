"""
Purpose: Animator aggregate (contract layer).
"""
from abc import ABC, abstractmethod
from typing import Optional

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest
from modules.shared.src.animator.taxonomy_animator_vo import AnimatorManifestVO

class AnimatorAggregate(ABC):
    """Root aggregate for the animator bounded context.

    Pipeline: read_manifest → calculate_timeline → write_manifest
    """
    @abstractmethod
    def read_manifest(self, file_path: FilePath) -> CompositorManifest:
        """Step 1: Read scripting manifest from disk."""
        ...

    @abstractmethod
    def calculate_timeline(
        self, manifest: CompositorManifest
    ) -> AnimatorManifestVO:
        """Step 2: Calculate animation timeline from manifest."""
        ...

    @abstractmethod
    def write_manifest(
        self, animator_manifest: AnimatorManifestVO, output_path: Optional[FilePath] = None, psd_path: Optional[str] = None
    ) -> FilePath:
        """Step 3: Generate and write animator manifest to disk."""
        ...

    @abstractmethod
    def orchestrate(self, manifest_path: FilePath, output_path: Optional[FilePath] = None, psd_path: Optional[str] = None) -> FilePath:
        """Run the full pipeline: read → calculate → write."""
        ...
