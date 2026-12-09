"""Dependency-aware agent generating the immutable scene-frame stream.

The agent owns only the aggregate surface (AES402 single ``execute`` entry
point). Per-stage verbs live on the injected ``CompositorCapability`` which
implements ``ICompositorProtocol``.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from pathlib import Path

from modules.compositor.src.contract_camera_projection_protocol import (
    ICameraProjectionProtocol,
)
from modules.compositor.src.contract_canvas_mapping_protocol import (
    ICanvasMappingProtocol,
)
from modules.compositor.src.contract_compositor_aggregate import (
    CompositorAggregate,
)
from modules.compositor.src.contract_compositor_frame_composition_protocol import (
    ICompositorFrameCompositionProtocol,
)
from modules.compositor.src.contract_compositor_protocol import (
    ICompositorProtocol,
)
from modules.compositor.src.contract_compositor_run_planning_protocol import (
    ICompositorRunPlanningProtocol,
)
from modules.compositor.src.contract_compositor_scene_assembly_protocol import (
    ICompositorSceneAssemblyProtocol,
)
from modules.compositor.src.contract_design_mockup_protocol import (
    IDesignMockupProtocol,
)
from modules.compositor.src.taxonomy_compositor_error import (
    CompositorError,
)
from modules.compositor.src.taxonomy_compositor_scene_vo import (
    SceneFrame,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CompositedSceneVO,
    CompositorOperationVO,
    CompositorRequestVO,
    CompositorResponseVO,
)
from modules.shared.src.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)


class CompositorOrchestrator(CompositorAggregate):
    """Plan one PSD into a scene description and stream its frame descriptors.

    The agent owns the sequence and the one-video reservation; planning the
    manifests, assembling the scene, and composing each frame sit behind
    the injected protocol seams. AES402: the aggregate exposes one
    ``execute`` entry point; the per-stage verbs live on the capability-seam
    protocol implemented by ``CompositorCapability``.

    AES405-11: injects 6 protocol subsystems:
    - ICompositorRunPlanningProtocol (run reservation and manifest archiving)
    - ICompositorSceneAssemblyProtocol (static scene graph)
    - ICompositorFrameCompositionProtocol (per-frame scene composition)
    - ICameraProjectionProtocol (perspective 3D camera)
    - IDesignMockupProtocol (2.5D design planes)
    - ICanvasMappingProtocol (shared coordinate mapping)
    """

    # ─── Block 1: Module Declaration ──────────────
    def __init__(
        self,
        capability: ICompositorProtocol,
        run_planning: ICompositorRunPlanningProtocol,
        scene_assembly: ICompositorSceneAssemblyProtocol,
        frame_composition: ICompositorFrameCompositionProtocol,
        camera_projection: ICameraProjectionProtocol,
        design_mockup: IDesignMockupProtocol,
        canvas_mapping: ICanvasMappingProtocol,
    ) -> None:
        self._capability = capability
        self._run_planning = run_planning
        self._scene_assembly = scene_assembly
        self._frame_composition = frame_composition
        self._camera_projection = camera_projection
        self._design_mockup = design_mockup
        self._canvas_mapping = canvas_mapping

    # ─── Block 2: Module Contract ─────────────
    def execute(
        self,
        request: CompositorRequestVO,
    ) -> CompositorResponseVO:
        """Run one requested Compositor verb and return its response envelope."""
        cap = self._capability
        op = request.operation
        if op is CompositorOperationVO.PREPARE_SCENE:
            if request.psd_path is None or request.work_dir is None:
                raise CompositorError(
                    "PREPARE_SCENE requires psd_path and work_dir on the request"
                )
            scene = cap.prepare_scene(request.psd_path, request.work_dir)
            return CompositorResponseVO(
                operation=op, scene=scene, stage=cap.stage
            )
        if op is CompositorOperationVO.ITER_FRAMES:
            if request.scene is None:
                raise CompositorError("ITER_FRAMES requires a prepared scene")
            stream = cap.iter_frames(request.scene)
            return CompositorResponseVO(
                operation=op, frame_stream=stream, stage=cap.stage
            )
        if op is CompositorOperationVO.SET_PROGRESS_CALLBACK:
            if request.progress_callback is not None:
                cap.set_progress_callback(request.progress_callback)
            return CompositorResponseVO(operation=op, stage=cap.stage)
        if op is CompositorOperationVO.CANCEL:
            cap.cancel()
            return CompositorResponseVO(operation=op, stage=cap.stage)
        if op is CompositorOperationVO.GET_ACTIVE:
            return CompositorResponseVO(
                operation=op, active=cap.active, stage=cap.stage
            )
        if op is CompositorOperationVO.GET_STAGE:
            return CompositorResponseVO(operation=op, stage=cap.stage)
        raise CompositorError(f"Unknown Compositor operation: {op}")

    # ─── Delegated protocol verbs ─────────────
    @property
    def active(self) -> bool:
        """Return whether the pipeline currently processes a video."""
        return self._capability.active

    @property
    def stage(self) -> PipelineStage:
        """Return the current pipeline stage."""
        return self._capability.stage

    def set_progress_callback(
        self, callback: Callable[[PipelineProgress], None]
    ) -> None:
        """Register the progress callback for pipeline stage events."""
        self._capability.set_progress_callback(callback)

    def cancel(self) -> None:
        """Request cancellation at the next safe sequential boundary."""
        self._capability.cancel()

    def prepare_scene(self, psd_path: Path, work_dir: Path) -> CompositedSceneVO:
        """Plan manifests and resolve the run-static scene description."""
        return self._capability.prepare_scene(psd_path, work_dir)

    def iter_frames(self, scene: CompositedSceneVO) -> Iterator[SceneFrame]:
        """Yield immutable frame descriptors on demand in monotonic order."""
        return self._capability.iter_frames(scene)

    # ─── Block 3: Module Helpers ─────────
    def __repr__(self) -> str:
        return f"CompositorOrchestrator(active={self._capability.active}, stage={self._capability.stage.value})"


__all__ = ["CompositorOrchestrator"]
