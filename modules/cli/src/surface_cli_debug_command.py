"""Smart CLI surface for the debug aggregate.

Delegates all visual-debug behavior to the debug-owned
:obj:`DebugAggregate`, closing the AES201 row 9 breach that
existed when this surface imported the four compositor debug protocols
directly.

Every verb dispatches through the aggregate's single ``execute`` entry
point (AES402); this surface builds the typed request VO and hands the
surface-level ``Path`` operands to it as ``FilePath`` VOs.
"""

from __future__ import annotations

from pathlib import Path

from modules.debug.src.contract_debug_aggregate import DebugAggregate
from modules.debug.src.taxonomy_debug_vo import (
    DebugOperationVO,
    DebugRequestVO,
    DebugSubdirVO,
)
from modules.shared.src.taxonomy_common_vo import FilePath
from modules.shared.src.taxonomy_path_vo import PsdFilePathVO


class DebugCommand:
    """Smart CLI surface over the compositor debug aggregate."""

    def __init__(self, aggregate: DebugAggregate) -> None:
        self._aggregate = aggregate

    @staticmethod
    def _filepath(path: Path | None) -> FilePath | None:
        return None if path is None else FilePath(value=str(path))

    def debug_dir(self, subdir: str, explicit: Path | None = None) -> Path:
        """Resolve a debug output directory owned by the compositor aggregate."""
        response = self._aggregate.execute(
            DebugRequestVO(
                operation=DebugOperationVO.RESOLVE_DEBUG_DIR,
                subdir=DebugSubdirVO(value=subdir),
                explicit_dir=self._filepath(explicit),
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
            DebugRequestVO(
                operation=DebugOperationVO.RUN_UI,
                file_path=file_path,
                frame_index=frame_index,
                output_path=self._filepath(output_path),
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
            DebugRequestVO(
                operation=DebugOperationVO.RUN_MOCKUP,
                file_path=file_path,
                frame_index=frame_index,
                output_dir=self._filepath(output_dir),
                contact_sheet=contact_sheet,
            )
        )
        return response.exit_code

    def run_cursor(
        self,
        file_path: PsdFilePathVO,
        frame_index: int | None = None,
        output_dir: Path | None = None,
    ) -> int:
        """Render isolated cursor trail and brush ring overlay debug frames."""
        response = self._aggregate.execute(
            DebugRequestVO(
                operation=DebugOperationVO.RUN_CURSOR,
                file_path=file_path,
                frame_index=frame_index,
                output_dir=self._filepath(output_dir),
            )
        )
        return response.exit_code

    def run_inspect(
        self,
        file_path: PsdFilePathVO,
        as_json: bool = False,
    ) -> int:
        """Print 2.5D scene geometry metrics and safe-zone camera coordinate mapping."""
        response = self._aggregate.execute(
            DebugRequestVO(
                operation=DebugOperationVO.RUN_INSPECT,
                file_path=file_path,
                as_json=as_json,
            )
        )
        return response.exit_code


__all__ = ["DebugCommand"]
