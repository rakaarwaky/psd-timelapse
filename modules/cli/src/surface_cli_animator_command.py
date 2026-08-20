"""
Purpose: CLI command entry point for animator operations — handles user interaction and delegates to animator orchestrator.
"""

from typing import Optional

from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.common.taxonomy_common_vo import FilePath


class AnimatorCommand:
    """CLI command handler for animator operations.

    Frontend layer — handles user interaction and terminal output.
    Delegates all logic to the animator orchestrator via aggregate contract.
    """

    def __init__(self, orchestrator: AnimatorAggregate):
        self._orchestrator = orchestrator

    def run_read_manifest(self, search_dir: Optional[FilePath] = None) -> None:
        """Read scripting manifest and display info."""
        print("Reading scripting manifest...")
        try:
            manifest = self._orchestrator.read_manifest(search_dir)
            print(f"  Total frames: {manifest.total_frames}")
            print(f"  FPS: {manifest.fps}")
            print(f"  Duration: {manifest.duration_seconds}s")
            print(f"  Layers: {len(manifest.layers)}")
            print("Manifest read complete.")
        except Exception as e:
            print(f"Error: {e}")

    def run_calculate_timeline(self, search_dir: Optional[FilePath] = None) -> None:
        """Read manifest and calculate animation timeline."""
        print("Calculating animation timeline...")
        try:
            manifest = self._orchestrator.read_manifest(search_dir)
            print(f"  Input: {len(manifest.layers)} layers, {manifest.total_frames} frames")
            self._orchestrator.calculate_timeline(manifest)
            print("  Output: animator entity created")
            print("Timeline calculation complete.")
        except Exception as e:
            print(f"Error: {e}")

    def run_write_manifest(
        self,
        search_dir: Optional[FilePath] = None,
        output_path: Optional[FilePath] = None,
    ) -> None:
        """Read manifest, calculate timeline, and write animator manifest."""
        print("Writing animator manifest...")
        try:
            manifest = self._orchestrator.read_manifest(search_dir)
            result = self._orchestrator.write_manifest(manifest, output_path)
            print(f"Animator manifest written to: {result.value}")
        except Exception as e:
            print(f"Error: {e}")

    def run_pipeline(
        self,
        search_dir: Optional[FilePath] = None,
        output_path: Optional[FilePath] = None,
    ) -> None:
        """Execute full animator pipeline and display results."""
        print("Running animator pipeline...")
        print("  Step 1/3: Reading scripting manifest...")
        try:
            result = self._orchestrator.orchestrate(search_dir)
            print("  Step 2/3: Calculating timeline... done")
            print("  Step 3/3: Writing animator manifest... done")
            print(f"Output written to: {result.value}")
            print("Pipeline complete.")
        except Exception as e:
            print(f"Pipeline failed: {e}")
