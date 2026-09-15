"""Thin CLI surface for Animator manifest diagnostics."""

from __future__ import annotations

from collections.abc import Sequence

from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.scripting.contract_scripting_aggregate import ScriptingAggregate


class AnimatorCommand:
    """Delegate Animator operations to typed Scripting and Animator aggregates."""

    def __init__(self, orchestrator: AnimatorAggregate) -> None:
        self._orchestrator = orchestrator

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


__all__: Sequence[str] = ("AnimatorCommand",)
