"""Compositor debug aggregate.

One typed interface (the ``DebugAggregate`` protocol) re-exposing the four
visual-debug contracts, so the CLI debug surface consumes a single aggregate
instead of importing four compositor protocols directly (AES201 row 9). The
concrete implementation ``CompositorDebugAggregate`` lives in
``agent_compositor_orchestrator.py`` and owns manifest staging, asset
preparation, and XDG debug-dir sweep, routing the certified debug output
size and default frame count through the shared constants so the hardcoded
``(1080, 1920)`` and the magic ``30`` fallback live in one place.
"""

from __future__ import annotations

from pathlib import Path

from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO


class DebugAggregate:
    """One typed interface for the compositor's visual-debug capabilities.

    A nominal class used for type annotations; the concrete
    :class:`CompositorDebugAggregate` (in ``agent_compositor_orchestrator``)
    implements every method.
    """

    def run_ui(
        self,
        file_path: PsdFilePathVO,
        frame_index: int = 0,
        output_path: Path | None = None,
    ) -> int:
        """Render a single transparent Photoshop UI shell frame."""
        msg = "DebugAggregate is an interface; use CompositorDebugAggregate"
        raise TypeError(msg)

    def run_mockup(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
        contact_sheet: bool = False,
    ) -> int:
        """Render debug frame(s) with safe-area overlays and optional contact sheet."""
        msg = "DebugAggregate is an interface; use CompositorDebugAggregate"
        raise TypeError(msg)

    def run_cursor(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> int:
        """Render isolated cursor trail and brush ring overlay debug frames."""
        msg = "DebugAggregate is an interface; use CompositorDebugAggregate"
        raise TypeError(msg)

    def run_inspect(
        self,
        file_path: PsdFilePathVO,
        as_json: bool = False,
    ) -> int:
        """Print 2.5D scene geometry metrics and safe-zone camera coordinate mapping."""
        msg = "DebugAggregate is an interface; use CompositorDebugAggregate"
        raise TypeError(msg)


__all__ = [
    "DebugAggregate",
]
