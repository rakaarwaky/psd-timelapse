"""Structured local run-evidence capability.

Every record written here passes through the single shared envelope
``RunEvidenceRecordVO`` (DEVOPS-11): one timestamp, run id, stage, status,
error code and detail, request id when the context carries one, and the
seconds elapsed since the run's evidence file opened. Progress payloads
(current, total, percent, message) ride on top of the envelope, never inside a
record shape of their own.
"""

import json
from collections.abc import Mapping
from pathlib import Path
from time import monotonic
from typing import TextIO

from modules.shared.src.common.contract_logging_protocol import AppLoggerProtocol
from modules.shared.src.common.taxonomy_common_vo import (
    FilePath,
    Uuid,
)
from modules.shared.src.common.taxonomy_pipeline_state_vo import PipelineStage
from modules.shared.src.common.utility_common_request_context import (
    current_request_id,
)
from modules.shared.src.system.contract_system_services_protocol import (
    SystemEvidenceProtocol,
)
from modules.shared.src.system.taxonomy_system_vo import (
    MessageVO,
    ProgressSnapshotVO,
    RunEvidenceRecordVO,
    RunPathsVO,
    ToggleVO,
)

_TERMINAL_STATUSES = frozenset(
    {
        PipelineStage.COMPLETED.value,
        PipelineStage.FAILED.value,
        PipelineStage.CANCELLED.value,
    }
)


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesSystemEvidence(SystemEvidenceProtocol):
    """Write lifecycle evidence as newline-delimited JSON records."""

    def __init__(self, logger: AppLoggerProtocol) -> None:
        """Take the app logging port the root layer wired in."""
        self._logger = logger
        self._paths: dict[Uuid, FilePath] = {}
        self._handles: dict[Uuid, TextIO] = {}
        self._opened_at: dict[Uuid, float] = {}

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def initialize(self, paths: RunPathsVO) -> ToggleVO:
        """Create or truncate the run evidence file."""
        evidence_path = Path(paths.log_path.value)
        evidence_path.parent.mkdir(parents=True, exist_ok=True)
        handle = evidence_path.open("w", encoding="utf-8", buffering=1)
        self._paths[paths.run_id] = paths.log_path
        self._handles[paths.run_id] = handle
        self._opened_at[paths.run_id] = monotonic()
        return ToggleVO(value=True)

    def record_progress(self, snapshot: ProgressSnapshotVO) -> ToggleVO:
        """Append one structured stage/progress record."""
        stage = snapshot.progress.stage.value
        record = RunEvidenceRecordVO(
            run_id=snapshot.run_id,
            status=stage if stage in _TERMINAL_STATUSES else "progress",
            stage=stage,
            duration=self._elapsed(snapshot.run_id),
            request_id=current_request_id(),
            details={
                "current": snapshot.progress.current,
                "total": snapshot.progress.total,
                "percent": snapshot.percent,
                "message": snapshot.message.value,
            },
        )
        self._append(snapshot.run_id, record.to_record())
        return ToggleVO(value=True)

    def record_error(
        self,
        run_id: Uuid,
        message: MessageVO,
        code: str = "",
        stage: str = "",
    ) -> ToggleVO:
        """Append one structured error record with code and stage context (O-02)."""
        record = RunEvidenceRecordVO(
            run_id=run_id,
            status="error",
            stage=stage or None,
            error_code=code or None,
            error_detail=message.value,
            duration=self._elapsed(run_id),
            request_id=current_request_id(),
        )
        self._append(run_id, record.to_record())
        return ToggleVO(value=True)

    def flush(self, run_id: Uuid) -> ToggleVO:
        """Write out and release one run's cached handle at its terminal state.

        Records are line-buffered and flushed on append, so this only matters
        for the handle: keeping it open after a run ended leaks a descriptor
        per run and holds the file open past the point anyone reads it. The
        path stays known so ``log_path`` keeps answering for finished runs.
        """
        self._opened_at.pop(run_id, None)
        handle = self._handles.pop(run_id, None)
        if handle is None:
            return ToggleVO(value=False)
        try:
            handle.flush()
            handle.close()
        except OSError as exc:
            self._logger.warning(
                "evidence flush failed for run %s: %s", run_id, exc
            )
            return ToggleVO(value=False)
        return ToggleVO(value=True)

    def log_path(self, run_id: Uuid) -> FilePath | None:
        """Return the evidence path for a known run."""
        return self._paths.get(run_id)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def _elapsed(self, run_id: Uuid) -> float | None:
        """Return seconds since this run's evidence file opened, if tracked."""
        opened_at = self._opened_at.get(run_id)
        return None if opened_at is None else round(monotonic() - opened_at, 3)

    def _append(self, run_id: Uuid, record: Mapping[str, object]) -> None:
        """Append one record, best-effort: evidence never fails a render (E2).

        FRD FR-005 keeps the primary run result authoritative, so a write that
        cannot land — closed handle, rotated-away file, full partition, or a
        value JSON cannot encode — is reported to the app log and dropped.
        """
        line = self._encode(record)
        if line is None:
            return
        handle = self._handles.get(run_id)
        if handle is not None:
            try:
                handle.write(line)
                handle.flush()
                return
            except (OSError, ValueError) as exc:
                self._logger.warning(
                    "evidence handle unusable for run %s, reopening: %s",
                    run_id,
                    exc,
                )
                self._handles.pop(run_id, None)
        evidence_path = self._paths.get(run_id)
        if evidence_path is None:
            return
        try:
            with Path(evidence_path.value).open("a", encoding="utf-8") as file_handle:
                file_handle.write(line)
        except OSError as exc:
            self._logger.warning(
                "evidence record dropped for run %s: %s", run_id, exc
            )

    def _encode(self, record: Mapping[str, object]) -> str | None:
        """Serialize one record, or None when it cannot be encoded."""
        try:
            return json.dumps(dict(record), sort_keys=True) + "\n"
        except (TypeError, ValueError) as exc:
            self._logger.warning("evidence record dropped: %s", exc)
            return None


__all__ = ["CapabilitiesSystemEvidence"]
