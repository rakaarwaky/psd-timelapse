"""Unit tests for AnimatorOrchestrator per-layer progress callback."""

from modules.animator.src.capabilities_animator_runner import AnimatorCapability
from modules.animator.src.capabilities_brush_path import BrushPathAnimator
from modules.animator.src.capabilities_drag_path import DragPathAnimator
from modules.animator.src.capabilities_manifest_writer import ManifestWriter
from modules.animator.src.taxonomy_animator_constant import ANIMATION_TYPE_NONE
from modules.scripting.src.taxonomy_manifest_vo import (
    LayerManifest,
    ScriptingManifest,
)
from modules.shared.src.taxonomy_common_vo import Rect2D


def _manifest() -> ScriptingManifest:
    layers = tuple(
        LayerManifest(
            id=f"layer-{i}",
            name=f"Layer {i}",
            bounds=Rect2D(x=10.0, y=20.0, width=100.0, height=50.0),
            animation_type=ANIMATION_TYPE_NONE,
            source_direction="center",
            visible_range=(0, 30),
        )
        for i in range(3)
    )
    return ScriptingManifest(
        psd_path="in.psd",
        total_frames=30,
        fps=30.0,
        duration_seconds=1.0,
        layers=layers,
    )


def _capability() -> AnimatorCapability:
    return AnimatorCapability(
        manifest_writer=ManifestWriter(),
        drag_animator=DragPathAnimator,
        brush_animator=BrushPathAnimator,
    )


def test_progress_callback_fires_per_layer() -> None:
    """progress_callback receives (current, total, layer_id) for each layer."""
    calls: list[tuple[int, int, str]] = []

    def callback(current: int, total: int, layer_id: str) -> None:
        calls.append((current, total, layer_id))

    _capability().calculate_timeline(_manifest(), progress_callback=callback)

    assert calls == [
        (1, 3, "layer-0"),
        (2, 3, "layer-1"),
        (3, 3, "layer-2"),
    ]


def test_progress_callback_is_optional() -> None:
    """calculate_timeline works with no progress_callback (None default)."""
    result = _capability().calculate_timeline(_manifest())

    assert len(result.layers) == 3
