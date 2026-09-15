"""Structured local run-evidence capability."""

import json
from collections.abc import Mapping
from pathlib import Path
from typing import TextIO

from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    Uuid,
)
from modules.shared.src.system.contract_system_services_protocol import (
    SystemEvidenceProtocol,
)
from modules.shared.src.system.taxonomy_system_vo import (
    MessageVO,
    ProgressSnapshotVO,
    RunPathsVO,
    ToggleVO,
)


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesSystemEvidence(SystemEvidenceProtocol):
    """Write lifecycle evidence as newline-delimited JSON records."""

    def __init__(self) -> None:
        self._paths: dict[Uuid, FilePath] = {}
        self._handles: dict[Uuid, TextIO] = {}

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def initialize(self, paths: RunPathsVO) -> ToggleVO:
        """Create or truncate the run evidence file."""
        evidence_path = Path(paths.log_path.value)
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        handle = evidence_path.open("w", encoding="utf-8", buffering=1)
        self._paths[paths.run_id] = paths.log_path
        self._handles[paths.run_id] = handle
        return ToggleVO(value=True)

    def record_progress(self, snapshot: ProgressSnapshotVO) -> ToggleVO:
        """Append one structured stage/progress record."""
        record = {
            "run_id": str(snapshot.run_id),
            "stage": snapshot.progress.stage.value,
            "current": snapshot.progress.current,
            "total": snapshot.progress.total,
            "percent": snapshot.percent,
            "message": snapshot.message.value,
        }
        self._append(snapshot.run_id, record)
        return ToggleVO(value=True)

    def record_error(
        self,
        run_id: Uuid,
        message: MessageVO,
        code: str = "",
        stage: str = "",
    ) -> ToggleVO:
        """Append one structured error record with code and stage context (O-02)."""
        record: dict[str, object] = {
            "run_id": str(run_id),
            "error": message.value,
        }
        if code:
            record["error_code"] = code
        if stage:
            record["stage"] = stage
        self._append(run_id, record)
        return ToggleVO(value=True)

    def log_path(self, run_id: Uuid) -> FilePath | None:
        """Return the evidence path for a known run."""
        return self._paths.get(run_id)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def _append(self, run_id: Uuid, record: Mapping[str, object]) -> None:
        """Best-effort append: never propagate I/O errors (FR-005 / E2)."""
        handle = self._handles.get(run_id)
        if handle is not None:
            try:
                handle.write(json.dumps(record, sort_keys=True) + "\n")
                handle.flush()
                return
            except (OSError, ValueError):
                pass
        evidence_path = self._paths.get(run_id)
        if evidence_path is None:
            return
        try:
            with Path(evidence_path.value).open(
                "a", encoding="utf-8"
            ) as file_handle:
                file_handle.write(json.dumps(record, sort_keys=True) + "\n")
        except (OSError, ValueError):
            pass


__all__ = ["CapabilitiesSystemEvidence"]
