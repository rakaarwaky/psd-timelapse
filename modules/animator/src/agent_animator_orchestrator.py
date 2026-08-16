"""
Purpose: Animator pipeline manager — coordinates the animation division: read_manifest → calculate_timeline → write_manifest.
"""

from typing import Optional

from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.animator.contract_animator_manifest_reader_protocol import (
    AnimatorManifestReaderPort,
)
from modules.shared.src.animator.contract_animator_manifest_writer_protocol import (
    AnimatorManifestWriterPort,
)
from modules.shared.src.animator.contract_timeline_processor_protocol import (
    TimelineProcessorProtocol,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.scripting.taxonomy_scripting_manifest_vo import CompositorManifest


class AnimatorOrchestrator(AnimatorAggregate):
    """Pipeline manager for the animator division.

    Responsibilities:
    - Read scripting manifest from previous division (scripting)
    - Coordinate timeline calculation
    - Write animator manifest for next division (compositor/rendering)

    The agent does NOT compute. It delegates to:
    - AnimatorManifestReaderPort (infrastructure: read manifest)
    - TimelineProcessorProtocol (capabilities: calculate timeline)
    - AnimatorManifestWriterPort (infrastructure: write manifest)
    """

    def __init__(
        self,
        manifest_reader: Optional[AnimatorManifestReaderPort] = None,
        manifest_writer: Optional[AnimatorManifestWriterPort] = None,
        timeline_processor: Optional[TimelineProcessorProtocol] = None,
    ) -> None:
        self._manifest_reader: Optional[AnimatorManifestReaderPort] = None
        self._manifest_writer: Optional[AnimatorManifestWriterPort] = None
        self._timeline_processor: Optional[TimelineProcessorProtocol] = None
        if manifest_reader is not None or manifest_writer is not None or timeline_processor is not None:
            self.wire(manifest_reader, manifest_writer, timeline_processor)

    def wire(
        self,
        manifest_reader: AnimatorManifestReaderPort,
        manifest_writer: AnimatorManifestWriterPort,
        timeline_processor: TimelineProcessorProtocol,
    ) -> None:
        """Inject protocol dependencies via DI."""
        self._manifest_reader = manifest_reader
        self._manifest_writer = manifest_writer
        self._timeline_processor = timeline_processor

    def read_manifest(self, search_dir: Optional[FilePath] = None) -> CompositorManifest:
        """Step 1: Read scripting manifest from disk.

        Delegates to: AnimatorManifestReaderPort
        """
        if self._manifest_reader is None:
            raise RuntimeError("AnimatorAgent not wired: manifest_reader is None")
        if search_dir is not None:
            file_path = self._manifest_reader.find_manifest(search_dir)
        else:
            file_path = self._manifest_reader.find_manifest()
        return self._manifest_reader.read_manifest(file_path)

    def calculate_timeline(self, manifest: CompositorManifest) -> dict:
        """Step 2: Calculate animation timeline from manifest.

        Delegates to: TimelineProcessorProtocol.create_animator
        Returns: animator entity (dict representation)
        """
        if self._timeline_processor is None:
            raise RuntimeError("AnimatorAgent not wired: timeline_processor is None")
        return self._timeline_processor.create_animator()

    def write_manifest(
        self,
        manifest: CompositorManifest,
        output_path: Optional[FilePath] = None,
        psd_path: Optional[str] = None,
    ) -> FilePath:
        """Step 3: Generate and write animator manifest to disk.

        Delegates to: AnimatorManifestWriterPort
        """
        if self._manifest_writer is None:
            raise RuntimeError("AnimatorAgent not wired: manifest_writer is None")
        animator_manifest = self._manifest_writer.generate_manifest(manifest)
        return self._manifest_writer.save_manifest(
            animator_manifest,
            output_path=output_path,
            psd_path=psd_path or manifest.psd_path,
        )

    def orchestrate(
        self,
        search_dir: Optional[FilePath] = None,
        output_path: Optional[FilePath] = None,
        psd_path: Optional[str] = None,
    ) -> FilePath:
        """Run the full animation pipeline.

        Pipeline:
        1. read_manifest    — get scripting output from previous division
        2. calculate_timeline — compute animation states
        3. write_manifest   — produce output for next division
        """
        manifest = self.read_manifest(search_dir)
        self.calculate_timeline(manifest)
        return self.write_manifest(
            manifest,
            output_path=output_path,
            psd_path=psd_path,
        )


AnimatorAgent = AnimatorOrchestrator
