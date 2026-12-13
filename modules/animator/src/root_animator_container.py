"""Composition root for the Animator feature."""

from modules.animator.src.agent_animator_orchestrator import AnimatorOrchestrator
from modules.animator.src.capabilities_animator_runner import AnimatorCapability
from modules.animator.src.capabilities_brush_path import BrushPathAnimator
from modules.animator.src.capabilities_drag_path import DragPathAnimator
from modules.animator.src.capabilities_manifest_writer import ManifestWriter
from modules.animator.src.contract_animator_protocol import (
    IAnimateBrushProtocol,
    IDragPathGeneratorProtocol,
    IManifestWriterProtocol,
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
    return AnimatorOrchestrator(capability=capability)


class AnimatorContainer:
    """Own the Animator feature composition and expose its aggregate entry point."""

    def __init__(
        self,
        manifest_writer: IManifestWriterProtocol | None = None,
        drag_animator: IDragPathGeneratorProtocol | None = None,
        brush_animator: IAnimateBrushProtocol | None = None,
    ) -> None:
        self._orchestrator = build_animator_orchestrator(
            manifest_writer,
            drag_animator,
            brush_animator,
        )

    @property
    def orchestrator(self) -> AnimatorOrchestrator:
        """Return the composed Animator aggregate."""
        return self._orchestrator


__all__ = ["AnimatorContainer", "build_animator_orchestrator"]
