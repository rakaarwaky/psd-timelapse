"""
Purpose: DI container that wires all animator module dependencies together.
"""

from modules.animator.src.agent_animator_orchestrator import AnimatorOrchestrator
from modules.animator.src.capabilities_manifest_writer import ManifestWriter
from modules.animator.src.capabilities_drag_path import DragPathAnimator
from modules.animator.src.capabilities_brush_path import BrushPathAnimator


from modules.shared.src.animator.contract_animator_aggregate import AnimatorAggregate

def build_animator_orchestrator(
    manifest_writer: type[ManifestWriter],
    drag_animator: type[DragPathAnimator],
    brush_animator: type[BrushPathAnimator],
) -> AnimatorOrchestrator:
    """Build the animator orchestrator with injected capabilities."""
    orchestrator = AnimatorOrchestrator(
        manifest_writer=manifest_writer,
        drag_animator=drag_animator,
        brush_animator=brush_animator,
    )
    if not isinstance(orchestrator, AnimatorAggregate):
        raise TypeError("AnimatorOrchestrator must implement AnimatorAggregate")
    return orchestrator

def build_animator_feature(
    manifest_writer: type[ManifestWriter],
    drag_animator: type[DragPathAnimator],
    brush_animator: type[BrushPathAnimator],
) -> dict[str, object]:
    """Build the animator feature graph and expose its orchestrator."""
    animator_orchestrator = build_animator_orchestrator(
        manifest_writer, drag_animator, brush_animator
    )
    return {"animator_orchestrator": animator_orchestrator}

class AnimatorContainer:
    """DI container for the animator module.

    Wires infrastructure adapters and capability protocols
    into the AnimatorAgent pipeline manager.
    """
    def __init__(
        self,
        manifest_writer=None,
        drag_animator=None,
        brush_animator=None,
    ):
        self._manifest_writer = manifest_writer or ManifestWriter
        self._drag_animator = drag_animator or DragPathAnimator
        self._brush_animator = brush_animator or BrushPathAnimator

        # Agent orchestrator
        self._orchestrator = build_animator_orchestrator(
            self._manifest_writer,
            self._drag_animator,
            self._brush_animator,
        )

    @property
    def orchestrator(self):
        return self._orchestrator
        
    @property
    def manifest_writer(self):
        return self._manifest_writer
        
    @property
    def drag_animator(self):
        return self._drag_animator
        
    @property
    def brush_animator(self):
        return self._brush_animator
