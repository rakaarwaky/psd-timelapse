"""Compositor debug aggregate.

One typed interface re-exposing the four visual-debug contracts, so the CLI
debug surface consumes a single aggregate instead of importing four compositor
protocols directly (AES201 row 9).

The interface methods are ``raise NotImplementedError`` stubs. The concrete
implementation ``CompositorDebugAggregate`` lives in
``agent_compositor_orchestrator.py`` and owns manifest staging, asset
preparation, and XDG debug-dir sweep.

Note: this module is a legacy nominal-style interface, not an ``ABC``
contract class. It intentionally uses ``NotImplementedError`` bodies
because the aggregate is implemented by a single concrete class in the
agent layer and is used only as a type annotation. Renaming the class
to an ``I*Protocol(ABC)`` with ``...`` stubs is out of scope for this
fix; the class is not referenced as an ABC anywhere in the codebase.
"""

from __future__ import annotations

from pathlib import Path

from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO


class ICompositorDebugProtocol:
    """One typed interface for the compositor's visual-debug capabilities.

    The concrete :class:`CompositorDebugAggregate`
    (in ``agent_compositor_orchestrator``) implements every method.
    All methods raise ``NotImplementedError`` — they are declared here
    solely as a type-annotation target, never instantiated directly.
    """

    def run_ui(
        self,
        file_path: PsdFilePathVO,
        frame_index: int = 0,
        output_path: Path | None = None,
    ) -> int:
        """Render a single transparent Photoshop UI shell frame."""
        raise NotImplementedError("ICompositorDebugProtocol is an interface; use CompositorDebugAggregate")

    def run_mockup(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
        contact_sheet: bool = False,
    ) -> int:
        """Render debug frame(s) with safe-area overlays and optional contact sheet."""
        raise NotImplementedError("ICompositorDebugProtocol is an interface; use CompositorDebugAggregate")

    def run_mockup_from_scene(
        self,
        scene: object,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> object:
        """Render mockup debug frames from a pre-built cached scene VO."""
        raise NotImplementedError("ICompositorDebugProtocol is an interface; use CompositorDebugAggregate")

    def run_cursor(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> int:
        """Render isolated cursor trail and brush ring overlay debug frames."""
        raise NotImplementedError("ICompositorDebugProtocol is an interface; use CompositorDebugAggregate")

    def run_cursor_from_scene(
        self,
        scene: object,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> None:
        """Render cursor debug frames from a pre-built cached scene VO."""
        raise NotImplementedError("ICompositorDebugProtocol is an interface; use CompositorDebugAggregate")

    def run_inspect(
        self,
        file_path: PsdFilePathVO,
        as_json: bool = False,
    ) -> int:
        """Print 2.5D scene geometry metrics and safe-zone camera coordinate mapping."""
        raise NotImplementedError("ICompositorDebugProtocol is an interface; use CompositorDebugAggregate")


# Backward-compatible alias: DebugAggregate -> ICompositorDebugProtocol
DebugAggregate = ICompositorDebugProtocol

__all__ = [
    "ICompositorDebugProtocol",
    "DebugAggregate",
]
