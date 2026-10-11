"""Thin CLI surface for Animator manifest diagnostics."""

from __future__ import annotations

from collections.abc import Sequence

from modules.shared.src.animator.contract_animator_aggregate import (
    AnimatorAggregate,
)
from modules.shared.src.animator.taxonomy_animator_vo import (
    AnimatorOperationVO,
    AnimatorRequestVO,
)
from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import (
    ManifestPathVO,
    PsdFilePathVO,
)
from modules.shared.src.scripting.contract_scripting_aggregate import (
    ScriptingAggregate,
)
from modules.shared.src.scripting.taxonomy_scripting_vo import (
    ScriptingOperationVO,
    ScriptingRequestVO,
    ScriptingResponseVO,
)
from modules.shared.src.scripting.taxonomy_scripting_error import (
    ScriptingError,
)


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
        response = self._orchestrator.execute(
            AnimatorRequestVO(
                operation=AnimatorOperationVO.ORCHESTRATE,
                manifest_path=manifest_path,
                output_path=output_path,
                psd_path=psd_path,
            )
        )
        if response.manifest_path is None:
            raise RuntimeError("Animator orchestrate response has no manifest_path")
        print(f"Animator manifest written to: {response.manifest_path.value}")
        return 0

    def run_psd_pipeline(
        self,
        file_path: PsdFilePathVO,
        scripting: ScriptingAggregate,
        manifest_output: ManifestPathVO | None = None,
        animator_output: FilePath | None = None,
    ) -> int:
        """Generate a Scripting manifest, then delegate to Animator."""
        response: ScriptingResponseVO = scripting.execute(
            ScriptingRequestVO(
                operation=ScriptingOperationVO.ORCHESTRATE,
                psd_path=file_path,
                output_path=manifest_output,
            )
        )
        if response.manifest_path is None:
            raise ScriptingError("Scripting orchestrate response has no manifest_path")
        return self.run_pipeline(
            FilePath(value=response.manifest_path.value),
            output_path=animator_output,
            psd_path=FilePath(value=file_path.value),
        )


__all__: Sequence[str] = ("AnimatorCommand",)
