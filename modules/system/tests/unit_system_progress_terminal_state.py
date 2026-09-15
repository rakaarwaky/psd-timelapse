"""Unit tests for terminal-state progress reporting (WP-03 item 3.2, finding LI-3).

A failed or cancelled run must not report the same 100 percent a completed run
does: it freezes at the last active-stage percentage.
"""

import pytest

from modules.shared.src.common.taxonomy_common_vo import Uuid
from modules.shared.src.common.taxonomy_pipeline_state_vo import (
    PipelineProgress,
    PipelineStage,
)
from modules.system.src.capabilities_system_progress import (
    CapabilitiesSystemProgress,
)

_ENCODING_AT_HALF = PipelineProgress(
    stage=PipelineStage.ENCODING, current=50, total=100, message="Encoding frame"
)
# Stage 6 of 6 with the encoding stage half done: (5 + 0.5) / 6 * 100.
_LAST_ACTIVE_PERCENT = (5.5 / 6.0) * 100.0


def test_completed_run_still_reports_one_hundred_percent() -> None:
    progress = CapabilitiesSystemProgress()
    run_id = Uuid()

    progress.snapshot(run_id, _ENCODING_AT_HALF)
    done = progress.snapshot(
        run_id, PipelineProgress(stage=PipelineStage.COMPLETED, message="Render done")
    )

    assert done.overall_percent == pytest.approx(100.0)


@pytest.mark.parametrize(
    "terminal_stage", [PipelineStage.FAILED, PipelineStage.CANCELLED]
)
def test_terminal_non_completed_run_freezes_at_last_active_percent(
    terminal_stage: PipelineStage,
) -> None:
    progress = CapabilitiesSystemProgress()
    run_id = Uuid()

    progress.snapshot(
        run_id, PipelineProgress(stage=PipelineStage.VALIDATING, message="validating")
    )
    progress.snapshot(run_id, _ENCODING_AT_HALF)
    frozen = progress.snapshot(
        run_id, PipelineProgress(stage=terminal_stage, message="encoder died")
    )

    assert frozen.progress.stage is terminal_stage
    assert frozen.message.value == "encoder died"
    assert frozen.overall_percent == pytest.approx(_LAST_ACTIVE_PERCENT)
    assert frozen.overall_percent < 100.0


def test_failed_run_percentage_never_rises_above_the_frozen_value() -> None:
    progress = CapabilitiesSystemProgress()
    run_id = Uuid()
    progress.snapshot(run_id, _ENCODING_AT_HALF)

    first = progress.snapshot(
        run_id, PipelineProgress(stage=PipelineStage.FAILED, message="boom")
    )
    second = progress.snapshot(
        run_id,
        PipelineProgress(stage=PipelineStage.FAILED, current=99, total=100, message=""),
    )

    assert first.overall_percent == pytest.approx(second.overall_percent)


def test_failure_before_any_active_progress_reports_zero_percent() -> None:
    progress = CapabilitiesSystemProgress()
    run_id = Uuid()

    frozen = progress.snapshot(
        run_id, PipelineProgress(stage=PipelineStage.FAILED, message="bad input")
    )

    assert frozen.overall_percent == pytest.approx(0.0)


def test_reset_clears_the_frozen_percentage_for_a_reused_run_id() -> None:
    progress = CapabilitiesSystemProgress()
    run_id = Uuid()
    progress.snapshot(run_id, _ENCODING_AT_HALF)
    progress.reset(run_id)

    frozen = progress.snapshot(
        run_id, PipelineProgress(stage=PipelineStage.CANCELLED, message="stopped")
    )

    assert frozen.overall_percent == pytest.approx(0.0)
