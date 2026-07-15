# PURPOSE: Animator aggregate (contract layer).

from abc import ABC, abstractmethod
from typing import Optional

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest
from .taxonomy_animator_domain_vo import AnimatorEntity


class AnimatorAggregate(ABC):
    """Root aggregate for the animator bounded context.

    Pipeline: read_manifest → generate_motion_paths → calculate_timeline
              → direct_camera → write_manifest
    """

    @abstractmethod
    def wire(
        self,
        manifest_reader: object,
        manifest_writer: object,
        timeline_processor: object,
    ) -> None:
        """Inject protocol dependencies via DI."""
        ...

    @abstractmethod
    def read_manifest(self, search_dir: Optional[FilePath] = None) -> CompositorManifest:
        """Step 1: Read scripting manifest from disk."""
        ...

    @abstractmethod
    def calculate_timeline(
        self, manifest: CompositorManifest
    ) -> AnimatorEntity:
        """Step 2: Calculate animation timeline from manifest."""
        ...

    @abstractmethod
    def write_manifest(
        self, manifest: CompositorManifest, output_path: Optional[FilePath] = None
    ) -> FilePath:
        """Step 3: Generate and write animator manifest to disk."""
        ...

    @abstractmethod
    def orchestrate(self, search_dir: Optional[FilePath] = None) -> FilePath:
        """Run the full pipeline: read → calculate → write."""
        ...
