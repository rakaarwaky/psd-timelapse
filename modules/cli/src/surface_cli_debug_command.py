"""Smart CLI surface for the compositor debug aggregate.

Delegates all visual-debug behavior to the compositor-owned
:obj:`CompositorDebugAggregate`, closing the AES201 row 9 breach that
existed when this surface imported the four compositor debug protocols
directly.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.compositor.contract_compositor_debug_aggregate import (
    CompositorDebugAggregateProtocol,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import CompositedSceneVO


class DebugCommand:
    """Smart CLI surface over the compositor debug aggregate."""

    def __init__(self, aggregate: CompositorDebugAggregateProtocol) -> None:
        self._aggregate = aggregate

    def debug_dir(self, subdir: str, explicit: Path | None = None) -> Path:
        """Resolve a debug output directory owned by the compositor aggregate."""
        return self._aggregate.debug_dir(subdir, explicit)

    def run_ui(
        self,
        file_path: PsdFilePathVO,
        frame_index: int = 0,
        output_path: Path | None = None,
    ) -> int:
        """Render a single transparent Photoshop UI shell frame."""
        return self._aggregate.run_ui(file_path, frame_index, output_path)

    def run_mockup(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
        contact_sheet: bool = False,
    ) -> int:
        """Render debug frame(s) with safe-area overlays and optional contact sheet."""
        return self._aggregate.run_mockup(
            file_path, frame_index, output_dir, contact_sheet
        )

    def run_mockup_from_scene(
        self,
        scene: CompositedSceneVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> Sequence[tuple[int, object]]:
        """Render mockup debug frames from a cached scene VO, skipping the pipeline."""
        return self._aggregate.run_mockup_from_scene(scene, frame_index, output_dir)

    def run_cursor(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> int:
        """Render isolated cursor trail and brush ring overlay debug frames."""
        return self._aggregate.run_cursor(file_path, frame_index, output_dir)

    def run_cursor_from_scene(
        self,
        scene: CompositedSceneVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> None:
        """Render cursor debug frames from a cached scene VO."""
        self._aggregate.run_cursor_from_scene(scene, frame_index, output_dir)

    def run_inspect(
        self,
        file_path: PsdFilePathVO,
        as_json: bool = False,
    ) -> int:
        """Print 2.5D scene geometry metrics and safe-zone camera coordinate mapping."""
        return self._aggregate.run_inspect(file_path, as_json)


__all__ = ["DebugCommand"]
