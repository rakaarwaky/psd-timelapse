"""Structured local run-evidence capability."""

import json
from collections.abc import Mapping
from pathlib import Path

from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    MessageVO,
    ToggleVO,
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


class CapabilitiesSystemEvidence(SystemEvidenceProtocol):
    """Write lifecycle evidence as newline-delimited JSON records."""

    def __init__(self) -> None:
        self._paths: dict[Uuid, FilePath] = {}

    def initialize(self, paths: RunPathsVO) -> ToggleVO:
        """Create or truncate the run evidence file."""
        evidence_path = Path(paths.log_path.value)
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        evidence_path.write_text("", encoding="utf-8")
        self._paths[paths.run_id] = paths.log_path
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

    def record_error(self, run_id: Uuid, message: MessageVO) -> ToggleVO:
        """Append one structured error record."""
        self._append(run_id, {"run_id": str(run_id), "error": message.value})
        return ToggleVO(value=True)

    def log_path(self, run_id: Uuid) -> FilePath | None:
        """Return the evidence path for a known run."""
        return self._paths.get(run_id)

    def _append(self, run_id: Uuid, record: Mapping[str, object]) -> None:
        evidence_path = self._paths.get(run_id)
        if evidence_path is None:
            return
        with Path(evidence_path.value).open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, sort_keys=True) + "\n")


__all__ = ["CapabilitiesSystemEvidence"]
