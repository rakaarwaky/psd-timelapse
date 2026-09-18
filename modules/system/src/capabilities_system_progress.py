"""Monotonic progress aggregation for the local P0 controller."""

from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.shared.src.system.contract_system_services_protocol import (
    SystemProgressProtocol,
)
from modules.shared.src.system.taxonomy_system_vo import MessageVO, ProgressSnapshotVO

_STAGE_INDEX = {
    PipelineStage.IDLE: 0,
    PipelineStage.VALIDATING: 1,
    PipelineStage.PLANNING: 2,
    PipelineStage.ANIMATING: 3,
    PipelineStage.COMPOSITING: 4,
    PipelineStage.ENCODING: 5,
    PipelineStage.COMPLETED: 6,
}
_STAGE_COUNT = 6


# ─── Block 1: Class Definition & Constructor ──────────────
class CapabilitiesSystemProgress(SystemProgressProtocol):
    """Aggregate progress monotonically for each run identity."""

    def __init__(self) -> None:
        self._last_percent: dict[Uuid, float] = {}

    # ─── Block 2: Public Contract (domain protocol ONLY) ─────
    def snapshot(
        self,
        run_id: Uuid,
        progress: PipelineProgress,
    ) -> ProgressSnapshotVO:
        """Return a bounded snapshot that never regresses for a run."""
        # Terminal stages (FAILED/CANCELLED) are frozen at the last active
        # percentage by `snapshot()` before any index lookup; the index
        # below is only consulted for the five active stages.
        if progress.stage in (PipelineStage.FAILED, PipelineStage.CANCELLED):
            # A terminal non-completed run freezes at its last active-stage
            # percentage instead of jumping to 100% (LI-3).
            frozen = self._last_percent.get(run_id, 0.0)
            return ProgressSnapshotVO(
                run_id=run_id,
                progress=progress,
                message=MessageVO(value=progress.message),
                overall_percent=frozen,
            )
        stage_percent = progress.percent
        stage_index = _STAGE_INDEX[progress.stage]
        overall_percent = ((stage_index + stage_percent / 100.0) / _STAGE_COUNT) * 100.0
        if progress.stage is PipelineStage.COMPLETED:
            overall_percent = 100.0
        previous = self._last_percent.get(run_id, 0.0)
        monotonic_percent = min(100.0, max(previous, overall_percent))
        self._last_percent[run_id] = monotonic_percent
        return ProgressSnapshotVO(
            run_id=run_id,
            progress=progress,
            message=MessageVO(value=progress.message),
            overall_percent=monotonic_percent,
        )

    def reset(self, run_id: Uuid) -> None:
        """Forget monotonic tracking for one finished run identity."""
        self._last_percent.pop(run_id, None)

    # ─── Block 3: Dunder Methods, Factories & Helpers ─────────
    def __repr__(self) -> str:
        return f"CapabilitiesSystemProgress(tracks={len(self._last_percent)})"


__all__ = ["CapabilitiesSystemProgress"]
