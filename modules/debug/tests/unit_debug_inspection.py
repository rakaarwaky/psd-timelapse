"""Unit tests for CapabilitiesDebugInspection frame composition.

A fake rasterizer adapter stands in for the renderer; no real rendering,
no PSD parsing. Tests assert the saved output path and basic pixel shape.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

from PIL import Image

from modules.compositor.src.contract_compositor_protocol import (
    IRasterizerProtocol,
)
from modules.compositor.src.taxonomy_compositor_vo import (
    CameraState,
)
from modules.debug.src.capabilities_debug_inspection import (
    CapabilitiesDebugInspection,
)
from modules.debug.src.taxonomy_debug_vo import (
    DebugCursorFrameRequestVO,
    DebugFrameRequestVO,
)
from modules.shared.src.taxonomy_common_vo import FilePath


class _FakeRasterizer(IRasterizerProtocol):
    def __init__(self) -> None:
        self.calls: list[object] = []

    def rasterize(self, scene_frame):  # type: ignore[override]
        self.calls.append(scene_frame)
        return Image.new("RGBA", (4, 4), (255, 0, 0, 128))


def test_compose_debug_frame_saves_output_and_returns_path(
    tmp_path: Path,
) -> None:
    rasterizer = _FakeRasterizer()
    inspection = CapabilitiesDebugInspection(rasterizer=rasterizer)
    out = tmp_path / "frame.png"
    request = DebugFrameRequestVO(
        camera=CameraState(),
        output_path=FilePath(value=str(out)),
        layers=(),
        frame_index=2,
        fps=24.0,
        output_size=(8, 8),
    )

    result = inspection.compose_debug_frame(request)

    assert result == request.output_path
    assert out.exists(), "expected frame PNG on disk"
    saved = Image.open(out)
    assert saved.size == (8, 8)


def test_compose_debug_frame_calls_rasterizer_with_frame(tmp_path: Path) -> None:
    rasterizer = _FakeRasterizer()
    inspection = CapabilitiesDebugInspection(rasterizer=rasterizer)
    out = tmp_path / "frame.png"
    request = DebugFrameRequestVO(
        camera=CameraState(),
        output_path=FilePath(value=str(out)),
        layers=(),
        frame_index=7,
        output_size=(8, 8),
    )

    inspection.compose_debug_frame(request)

    assert len(rasterizer.calls) == 1
    called_frame = rasterizer.calls[0]
    assert called_frame.frame_index == 7
    assert called_frame.output_size == (8, 8)


def test_compose_cursor_frame_without_cursor(tmp_path: Path) -> None:
    inspection = CapabilitiesDebugInspection(
        rasterizer=MagicMock(spec=IRasterizerProtocol)
    )
    out = tmp_path / "cursor.png"
    request = DebugCursorFrameRequestVO(
        output_path=FilePath(value=str(out)),
        cursor_path=None,
        frame_index=0,
        output_size=(8, 8),
    )

    result = inspection.compose_cursor_frame(request)

    assert result == request.output_path
    assert out.exists()
    assert Image.open(out).size == (8, 8)


def test_compose_cursor_frame_with_cursor_overlay(tmp_path: Path) -> None:
    overlay = tmp_path / "overlay.png"
    Image.new("RGBA", (8, 8), (0, 255, 0, 200)).save(overlay)

    inspection = CapabilitiesDebugInspection(
        rasterizer=MagicMock(spec=IRasterizerProtocol)
    )
    out = tmp_path / "cursor.png"
    request = DebugCursorFrameRequestVO(
        output_path=FilePath(value=str(out)),
        cursor_path=FilePath(value=str(overlay)),
        frame_index=1,
        output_size=(8, 8),
    )

    result = inspection.compose_cursor_frame(request)

    assert result == request.output_path
    assert out.exists()


def test_compose_cursor_frame_ignores_missing_cursor_file(tmp_path: Path) -> None:
    inspection = CapabilitiesDebugInspection(
        rasterizer=MagicMock(spec=IRasterizerProtocol)
    )
    out = tmp_path / "cursor.png"
    request = DebugCursorFrameRequestVO(
        output_path=FilePath(value=str(out)),
        cursor_path=FilePath(value=str(tmp_path / "nope.png")),
        frame_index=0,
        output_size=(8, 8),
    )

    result = inspection.compose_cursor_frame(request)
    assert result == request.output_path
    assert out.exists()


def test_repr() -> None:
    inspection = CapabilitiesDebugInspection(
        rasterizer=MagicMock(spec=IRasterizerProtocol)
    )
    assert repr(inspection) == "CapabilitiesDebugInspection()"
