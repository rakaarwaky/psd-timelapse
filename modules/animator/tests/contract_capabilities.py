"""Contract tests for concrete Animator capabilities."""

from modules.animator.src.capabilities_brush_path import BrushPathAnimator
from modules.animator.src.capabilities_drag_path import DragPathAnimator
from modules.animator.src.capabilities_manifest_writer import ManifestWriter
from modules.shared.src.animator.contract_animate_brush_protocol import (
    AnimateBrushProtocol,
)
from modules.shared.src.animator.contract_drag_path_protocol import (
    DragPathGeneratorProtocol,
)
from modules.shared.src.animator.contract_manifest_writer_protocol import (
    ManifestWriterProtocol,
)


def test_path_capabilities_implement_protocols() -> None:
    assert isinstance(BrushPathAnimator(), AnimateBrushProtocol)
    assert isinstance(DragPathAnimator(), DragPathGeneratorProtocol)


def test_manifest_writer_implements_protocol() -> None:
    assert isinstance(ManifestWriter(), ManifestWriterProtocol)
