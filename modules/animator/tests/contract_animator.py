"""Contract tests for concrete Animator capabilities."""

from modules.animator.src.capabilities_brush_path import BrushPathAnimator
from modules.animator.src.capabilities_drag_path import DragPathAnimator
from modules.animator.src.capabilities_manifest_writer import ManifestWriter
from modules.animator.src.contract_animator_protocol import (
    IAnimateBrushProtocol,
    IDragPathGeneratorProtocol,
    IManifestWriterProtocol,
)


def test_path_capabilities_implement_protocols() -> None:
    assert isinstance(BrushPathAnimator(), IAnimateBrushProtocol)
    assert isinstance(DragPathAnimator(), IDragPathGeneratorProtocol)


def test_manifest_writer_implements_protocol() -> None:
    assert isinstance(ManifestWriter(), IManifestWriterProtocol)
