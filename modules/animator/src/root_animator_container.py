"""Composition root for the Animator feature."""

from modules.animator.src.agent_animator_orchestrator import AnimatorOrchestrator
from modules.animator.src.capabilities_animator_runner import AnimatorCapability
from modules.animator.src.capabilities_brush_path import BrushPathAnimator
from modules.animator.src.capabilities_drag_path import DragPathAnimator
from modules.animator.src.capabilities_manifest_writer import ManifestWriter
from modules.animator.src.contract_animate_brush_protocol import (
    IAnimateBrushProtocol,
)
from modules.animator.src.contract_animator_aggregate import AnimatorAggregate
from modules.animator.src.contract_animator_manifest_writer_protocol import (
    IManifestWriterProtocol,
)
from modules.animator.src.contract_drag_path_protocol import (
    IDragPathGeneratorProtocol,
)


def build_animator_orchestrator(
    manifest_writer: IManifestWriterProtocol | None = None,
    drag_animator: IDragPathGeneratorProtocol | None = None,
    brush_animator: IAnimateBrushProtocol | None = None,
) -> AnimatorOrchestrator:
    """Build and validate the Animator dependency graph."""
    resolved_writer = manifest_writer or ManifestWriter()
    resolved_drag = drag_animator or DragPathAnimator()
    resolved_brush = brush_animator or BrushPathAnimator()
    capability = AnimatorCapability(
        manifest_writer=resolved_writer,
        drag_animator=resolved_drag,
        brush_animator=resolved_brush,
    )
    orchestrator = AnimatorOrchestrator(
        capability=capability,
        manifest_writer=resolved_writer,
        drag_animator=resolved_drag,
        brush_animator=resolved_brush,
    )
    if not isinstance(orchestrator, AnimatorAggregate):
        raise TypeError("AnimatorOrchestrator must implement AnimatorAggregate")
    return orchestrator


class AnimatorContainer:
    """Own the Animator feature composition and expose its aggregate entry point."""

    def __init__(
        self,
        manifest_writer: IManifestWriterProtocol | None = None,
        drag_animator: IDragPathGeneratorProtocol | None = None,
        brush_animator: IAnimateBrushProtocol | None = None,
    ) -> None:
        self._manifest_writer = manifest_writer or ManifestWriter()
        self._drag_animator = drag_animator or DragPathAnimator()
        self._brush_animator = brush_animator or BrushPathAnimator()
        self._orchestrator = build_animator_orchestrator(
            self._manifest_writer,
            self._drag_animator,
            self._brush_animator,
        )

    @property
    def orchestrator(self) -> AnimatorOrchestrator:
        """Return the composed Animator aggregate."""
        return self._orchestrator

    @property
    def manifest_writer(self) -> IManifestWriterProtocol:
        """Return the manifest writer dependency."""
        return self._manifest_writer

    @property
    def drag_animator(self) -> IDragPathGeneratorProtocol:
        """Return the drag-path dependency."""
        return self._drag_animator

    @property
    def brush_animator(self) -> IAnimateBrushProtocol:
        """Return the brush-path dependency."""
        return self._brush_animator


__all__ = ["AnimatorContainer", "build_animator_orchestrator"]
