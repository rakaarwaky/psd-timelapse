"""Smart CLI surface for the compositor debug aggregate.

Delegates all visual-debug behavior to the compositor-owned
:obj:`CompositorDebugAggregate`, closing the AES201 row 9 breach that
existed when this surface imported the four compositor debug protocols
directly.

Every verb dispatches through the aggregate's single ``execute`` entry
point (AES402); this surface builds the typed request VO and hands the
surface-level ``Path`` operands to it as ``FilePath`` VOs.
"""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from modules.shared.src.common.taxonomy_common_vo import FilePath
from modules.shared.src.common.taxonomy_path_vo import PsdFilePathVO
from modules.shared.src.compositor.contract_compositor_debug_aggregate import (
    CompositorDebugAggregate,
)
from modules.shared.src.compositor.taxonomy_compositor_debug_vo import (
    CompositorDebugRequestVO,
    DebugOperationVO,
    DebugSubdirVO,
)
from modules.shared.src.compositor.taxonomy_compositor_vo import CompositedSceneVO


class DebugCommand:
    """Smart CLI surface over the compositor debug aggregate."""

    def __init__(self, aggregate: CompositorDebugAggregate) -> None:
        self._aggregate = aggregate

    def debug_dir(self, subdir: str, explicit: Path | None = None) -> Path:
        """Resolve a debug output directory owned by the compositor aggregate."""
        response = self._aggregate.execute(
            CompositorDebugRequestVO(
                operation=DebugOperationVO.RESOLVE_DEBUG_DIR,
                subdir=DebugSubdirVO(value=subdir),
                explicit_dir=None
                if explicit is None
                else FilePath(value=str(explicit)),
            )
        )
        if response.debug_dir is None:
            raise ValueError("debug aggregate returned no debug_dir")
        return Path(response.debug_dir.value)

    def run_ui(
        self,
        file_path: PsdFilePathVO,
        frame_index: int = 0,
        output_path: Path | None = None,
    ) -> int:
        """Render a single transparent Photoshop UI shell frame."""
        response = self._aggregate.execute(
            CompositorDebugRequestVO(
                operation=DebugOperationVO.RUN_UI,
                file_path=file_path,
                frame_index=frame_index,
                output_path=None
                if output_path is None
                else FilePath(value=str(output_path)),
            )
        )
        return response.exit_code

    def run_mockup(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
        contact_sheet: bool = False,
    ) -> int:
        """Render debug frame(s) with safe-area overlays and optional contact sheet."""
        response = self._aggregate.execute(
            CompositorDebugRequestVO(
                operation=DebugOperationVO.RUN_MOCKUP,
                file_path=file_path,
                frame_index=frame_index,
                output_dir=None
                if output_dir is None
                else FilePath(value=str(output_dir)),
                contact_sheet=contact_sheet,
            )
        )
        return response.exit_code

    def run_mockup_from_scene(
        self,
        scene: CompositedSceneVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> Sequence[tuple[int, object]]:
        """Render mockup debug frames from a cached scene VO, skipping the pipeline."""
        response = self._aggregate.execute(
            CompositorDebugRequestVO(
                operation=DebugOperationVO.RUN_MOCKUP_FROM_SCENE,
                scene=scene,
                frame_index=frame_index,
                output_dir=None
                if output_dir is None
                else FilePath(value=str(output_dir)),
            )
        )
        frames = response.rendered_frames
        return frames if isinstance(frames, Sequence) else ()

    def run_cursor(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> int:
        """Render isolated cursor trail and brush ring overlay debug frames."""
        response = self._aggregate.execute(
            CompositorDebugRequestVO(
                operation=DebugOperationVO.RUN_CURSOR,
                file_path=file_path,
                frame_index=frame_index,
                output_dir=None
                if output_dir is None
                else FilePath(value=str(output_dir)),
            )
        )
        return response.exit_code

    def run_cursor_from_scene(
        self,
        scene: CompositedSceneVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> None:
        """Render cursor debug frames from a cached scene VO."""
        self._aggregate.execute(
            CompositorDebugRequestVO(
                operation=DebugOperationVO.RUN_CURSOR_FROM_SCENE,
                scene=scene,
                frame_index=frame_index,
                output_dir=None
                if output_dir is None
                else FilePath(value=str(output_dir)),
            )
        )

    def run_inspect(
        self,
        file_path: PsdFilePathVO,
        as_json: bool = False,
    ) -> int:
        """Print 2.5D scene geometry metrics and safe-zone camera coordinate mapping."""
        response = self._aggregate.execute(
            CompositorDebugRequestVO(
                operation=DebugOperationVO.RUN_INSPECT,
                file_path=file_path,
                as_json=as_json,
            )
        )
        return response.exit_code


__all__ = ["DebugCommand"]
