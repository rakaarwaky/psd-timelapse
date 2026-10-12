"""Compositor debug aggregate.

One typed interface re-exposing the four visual-debug contracts, so the CLI
debug surface consumes a single aggregate instead of importing four compositor
protocols directly (AES201 row 9).

The interface methods are abstract (``...`` bodies, no implementation). The
concrete implementation ``CompositorDebugAggregate`` lives in
``capabilities_compositor_debug.py`` and owns manifest staging, asset
preparation, and XDG debug-dir sweep. The class is a nominal annotation
target: it is never instantiated directly, and its methods carry no
executable logic.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path

from PIL import Image

from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.compositor.taxonomy_compositor_vo import CompositedSceneVO


class CompositorDebugAggregateProtocol(ABC):
    """One typed interface for the compositor's visual-debug capabilities.

    The concrete :class:`CompositorDebugAggregate`
    (in ``capabilities_compositor_debug``) implements every method.
    All methods are abstract; this class is a type-annotation target and
    is never instantiated directly.
    """

    @abstractmethod
    def debug_dir(self, subdir: str, explicit: Path | None = None) -> Path:
        """Resolve a debug output directory, sweeping stale frames when default."""
        ...

    @abstractmethod
    def run_ui(
        self,
        file_path: PsdFilePathVO,
        frame_index: int = 0,
        output_path: Path | None = None,
    ) -> int:
        """Render a single transparent Photoshop UI shell frame."""
        ...

    @abstractmethod
    def run_mockup(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
        contact_sheet: bool = False,
    ) -> int:
        """Render debug frame(s) with safe-area overlays and optional contact sheet."""
        ...

    @abstractmethod
    def run_mockup_from_scene(
        self,
        scene: CompositedSceneVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> list[tuple[int, Image.Image]]:
        """Render mockup debug frames from a pre-built cached scene VO.

        The second element is a PIL Image; typed ``object`` here so the
        contract layer does not import PIL. Implementors narrow to
        ``list[tuple[int, Image.Image]]`` via ``_render_mockup_frames``.
        """
        ...

    @abstractmethod
    def run_cursor(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> int:
        """Render isolated cursor trail and brush ring overlay debug frames."""
        ...

    @abstractmethod
    def run_cursor_from_scene(
        self,
        scene: CompositedSceneVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> None:
        """Render cursor debug frames from a pre-built cached scene VO."""
        ...

    @abstractmethod
    def run_inspect(
        self,
        file_path: PsdFilePathVO,
        as_json: bool = False,
    ) -> int:
        """Print 2.5D scene geometry metrics and safe-zone camera coordinate mapping."""
        ...


__all__ = ["CompositorDebugAggregateProtocol"]
