"""Thin CLI surface for Animator manifest diagnostics."""

from __future__ import annotations

from collections.abc import Sequence

from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_manifest_vo import CompositorManifest
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)


class AnimatorCommand:
    """Delegate Animator operations to typed Scripting and Animator aggregates."""

    def __init__(self, orchestrator: AnimatorAggregate) -> None:
        self._orchestrator = orchestrator

    def run_read_manifest(self, manifest_path: FilePath) -> int:
        """Print summary information from one Scripting manifest."""
        manifest = self._orchestrator.read_manifest(manifest_path)
        print(
            f"Manifest {manifest_path.value}: "
            f"{manifest.total_frames} frames at {manifest.fps:g} FPS, "
            f"{len(manifest.layers)} layers"
        )
        return 0

    def run_calculate_timeline(self, manifest_path: FilePath) -> int:
        """Calculate and print a deterministic Animator timeline summary."""
        manifest = self._orchestrator.read_manifest(manifest_path)
        timeline = self._orchestrator.calculate_timeline(manifest)
        print(
            f"Timeline: {len(timeline.actions)} actions, "
            f"{timeline.duration:g} seconds at {timeline.frame_rate:g} FPS"
        )
        return 0

    def run_write_manifest(
        self,
        manifest_path: FilePath,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
    ) -> int:
        """Calculate and write one Animator manifest."""
        manifest = self._orchestrator.read_manifest(manifest_path)
        animator_manifest = self._orchestrator.calculate_timeline(manifest)
        resolved_psd_path = psd_path or _manifest_psd_path(manifest)
        saved_path = self._orchestrator.write_manifest(
            animator_manifest,
            output_path=output_path,
            psd_path=resolved_psd_path,
        )
        print(f"Animator manifest written to: {saved_path.value}")
        return 0

    def run_pipeline(
        self,
        manifest_path: FilePath,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
    ) -> int:
        """Run the Animator aggregate pipeline and print its output path."""
        saved_path = self._orchestrator.orchestrate(
            manifest_path,
            output_path=output_path,
            psd_path=psd_path,
        )
        print(f"Animator manifest written to: {saved_path.value}")
        return 0

    def run_psd_pipeline(
        self,
        file_path: PsdFilePathVO,
        scripting: ScriptingAggregate,
        manifest_output: ManifestPathVO | None = None,
        animator_output: FilePath | None = None,
    ) -> int:
        """Generate a Scripting manifest, then delegate to Animator."""
        manifest_path = scripting.orchestrate(
            file_path,
            output_path=manifest_output,
        )
        return self.run_pipeline(
            FilePath(value=manifest_path.value),
            output_path=animator_output,
            psd_path=FilePath(value=file_path.value),
        )


def _manifest_psd_path(manifest: CompositorManifest) -> FilePath | None:
    """Convert an optional manifest PSD path into the common path VO."""
    if not manifest.psd_path:
        return None
    return FilePath(value=manifest.psd_path)


__all__: Sequence[str] = ("AnimatorCommand",)
