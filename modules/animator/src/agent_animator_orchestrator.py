"""Coordinate the Scripting-to-Animator manifest transformation."""

from collections.abc import Callable
from typing import cast

from modules.animator.src.contract_animate_brush_protocol import (
    IAnimateBrushProtocol,
)
from modules.animator.src.contract_animator_aggregate import (
    AnimatorAggregate,
)
from modules.animator.src.contract_animator_manifest_writer_protocol import (
    IManifestWriterProtocol,
)
from modules.animator.src.contract_animator_protocol import (
    IAnimatorProtocol,
)
from modules.animator.src.contract_drag_path_protocol import (
    IDragPathGeneratorProtocol,
)
from modules.animator.src.taxonomy_animator_error import (
    AnimatorError,
)
from modules.animator.src.taxonomy_animator_vo import (
    AnimatorManifestVO,
    AnimatorOperationVO,
    AnimatorRequestVO,
    AnimatorResponseVO,
)
from modules.scripting.src.taxonomy_manifest_vo import ScriptingManifest
from modules.shared.src.taxonomy_common_vo import FilePath

_TimelineCallback = Callable[[int, int, str], None]


class AnimatorOrchestrator(AnimatorAggregate):
    """Single entry point over the Animator feature.

    AES402 shape: the aggregate surface is exactly one ``execute`` method,
    dispatching on the request operation and delegating to the injected
    capability's protocol verbs.

    AES405-11: injects 3 protocol subsystems:
    - IManifestWriterProtocol (manifest persistence)
    - IDragPathGeneratorProtocol (drag keyframe generation)
    - IAnimateBrushProtocol (brush keyframe generation)
    """

    # ─── Block 1: Module Declaration ──────────────
    def __init__(
        self,
        capability: IAnimatorProtocol,
        manifest_writer: IManifestWriterProtocol,
        drag_animator: IDragPathGeneratorProtocol,
        brush_animator: IAnimateBrushProtocol,
    ) -> None:
        self._capability = capability
        self._manifest_writer = manifest_writer
        self._drag_animator = drag_animator
        self._brush_animator = brush_animator

    # ─── Block 2: Module Contract ─────────────
    def execute(
        self,
        request: AnimatorRequestVO,
    ) -> AnimatorResponseVO:
        """Dispatch one requested Animator verb to its seam implementation."""
        cap = self._capability
        manifest = request.scripting_manifest
        if request.operation is AnimatorOperationVO.READ_MANIFEST:
            if request.manifest_path is None:
                raise AnimatorError("read_manifest requires manifest_path")
            read_value = cap.read_manifest(request.manifest_path)
            return AnimatorResponseVO(
                operation=request.operation, manifest_value=read_value
            )
        if request.operation is AnimatorOperationVO.CALCULATE_TIMELINE:
            if manifest is None:
                raise AnimatorError("calculate_timeline requires scripting_manifest")
            timeline_value = cap.calculate_timeline(
                cast(ScriptingManifest, manifest),
                progress_callback=cast(_TimelineCallback, request.progress_callback),
            )
            return AnimatorResponseVO(
                operation=request.operation, manifest_value=timeline_value
            )
        if request.operation is AnimatorOperationVO.WRITE_MANIFEST:
            if request.animator_manifest is None:
                raise AnimatorError("write_manifest requires animator_manifest")
            write_path = cap.write_manifest(
                request.animator_manifest,
                output_path=request.output_path,
                psd_path=request.psd_path,
            )
            return AnimatorResponseVO(
                operation=request.operation, manifest_path=write_path
            )
        if request.operation is AnimatorOperationVO.ORCHESTRATE:
            if request.manifest_path is None:
                raise AnimatorError("orchestrate requires manifest_path")
            orch_path = cap.orchestrate(
                manifest_path=request.manifest_path,
                output_path=request.output_path,
                psd_path=request.psd_path,
                progress_callback=cast(_TimelineCallback, request.progress_callback),
            )
            return AnimatorResponseVO(
                operation=request.operation, manifest_path=orch_path
            )
        raise AnimatorError(f"Unknown Animator operation: {request.operation!r}")

    # ─── Capability seam verbs (delegated by execute) ────────
    def read_manifest(self, file_path: FilePath) -> ScriptingManifest:
        """Read one typed, bounds-bearing Scripting manifest."""
        return self._capability.read_manifest(file_path)

    def calculate_timeline(
        self,
        manifest: ScriptingManifest,
        progress_callback: Callable[[int, int, str], None] | None = None,
    ) -> AnimatorManifestVO:
        """Generate geometry-aware keyframes while preserving layer metadata."""
        return self._capability.calculate_timeline(
            manifest, progress_callback=progress_callback
        )

    def write_manifest(
        self,
        animator_manifest: AnimatorManifestVO,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
    ) -> FilePath:
        """Write one generated Animator manifest."""
        return self._capability.write_manifest(
            animator_manifest, output_path=output_path, psd_path=psd_path
        )

    def orchestrate(
        self,
        manifest_path: FilePath,
        output_path: FilePath | None = None,
        psd_path: FilePath | None = None,
        progress_callback: Callable[[int, int, str], None] | None = None,
    ) -> FilePath:
        """Run read, geometry-aware calculation, and write in order."""
        return self._capability.orchestrate(
            manifest_path=manifest_path,
            output_path=output_path,
            psd_path=psd_path,
            progress_callback=progress_callback,
        )

    # ─── Block 3: Module Helpers ─────────
    def __repr__(self) -> str:
        return "AnimatorOrchestrator()"


__all__ = ["AnimatorOrchestrator"]
