//! `psd-tui` — Pure state transitions: worker reports and refreshed rows.
//!
//! The renderer only ever sees a fully folded state, so every merge lives here:
//! a worker report updates the busy marker plus one row or one toast, and a
//! refreshed job list keeps the telemetry of the jobs that survived it.

use psd_job::taxonomy_job_vo::JobProgressVO;

use crate::taxonomy_tui_busy_vo::TuiBusy;
use crate::taxonomy_tui_job_vo::TuiJobRow;
use crate::taxonomy_tui_outcome_vo::{TuiRunOutcomeVO, TuiStepOutcomeVO};
use crate::taxonomy_tui_report_event::TuiWorkerReport;
use crate::taxonomy_tui_stage_vo::TuiStageState;
use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::taxonomy_tui_toast_vo::TuiToast;
use crate::utility_tui_display_format::short_job_id;

/// Fold one worker report into the state: busy marker, stage rows, toast.
pub fn apply_worker_report(state: &mut InteractiveTuiState, report: TuiWorkerReport) {
    match report {
        TuiWorkerReport::JobPrepared { input, result } => {
            state.busy = TuiBusy::Idle;
            match result {
                Ok(job_id) => {
                    state.toast = TuiToast::success(format!(
                        "job {} prepared and queued — press r to render",
                        short_job_id(&job_id)
                    ));
                }
                Err(error) => {
                    state.overlay = crate::taxonomy_tui_overlay_vo::TuiOverlay::NewJob(
                        crate::taxonomy_tui_overlay_vo::NewJobOverlay::with_error(
                            input.value(),
                            format!("job run failed: {error}"),
                        ),
                    );
                    state.toast = TuiToast::error("job preparation failed");
                }
            }
        }
        TuiWorkerReport::RenderFinished { job_id, outcome } => {
            state.busy = TuiBusy::Idle;
            state.toast = match outcome {
                TuiStepOutcomeVO::Succeeded(detail) => TuiToast::success(format!(
                    "job {} rendered -> {detail}",
                    short_job_id(&job_id)
                )),
                TuiStepOutcomeVO::Failed(detail) => TuiToast::error(format!(
                    "render failed: {detail} — press s to refresh, then n to queue a new run"
                )),
            };
        }
        TuiWorkerReport::StageFinished { index, outcome } => {
            let Some(slot) = state.pipeline.stages.get_mut(index.get()) else {
                return;
            };
            match outcome {
                TuiStepOutcomeVO::Succeeded(detail) => {
                    *slot = TuiStageState::Done(detail);
                    if let Some(next) = state.pipeline.stages.get_mut(index.get() + 1) {
                        *next = TuiStageState::Running;
                    }
                }
                TuiStepOutcomeVO::Failed(detail) => *slot = TuiStageState::Failed(detail),
            }
        }
        TuiWorkerReport::PipelineFinished { outcome } => {
            state.busy = TuiBusy::Idle;
            state.toast = match outcome {
                TuiRunOutcomeVO::Completed => {
                    TuiToast::success("pipeline complete — .ecproj ready")
                }
                TuiRunOutcomeVO::Failed(detail) => {
                    TuiToast::error(format!("pipeline failed: {detail}"))
                }
            };
        }
    }
}

/// Replace the job list while keeping the last-known telemetry of the jobs that
/// survived the refresh, then clamp the selection to the new length.
pub fn merge_job_rows(state: &mut InteractiveTuiState, rows: Vec<TuiJobRow>) {
    let previous = std::mem::take(&mut state.jobs);
    state.jobs = rows
        .into_iter()
        .map(|mut row| {
            if let Some(old) = previous.iter().find(|old| old.job_id == row.job_id) {
                row.percent = old.percent.or(row.percent);
                row.stage = old.stage.clone().or(row.stage);
            }
            row
        })
        .collect();
    if state.jobs.is_empty() {
        state.selected = 0;
    } else if state.selected >= state.jobs.len() {
        state.selected = state.jobs.len() - 1;
    }
}

/// Fold one `job status` snapshot into the matching row.
pub fn apply_job_progress(state: &mut InteractiveTuiState, progress: &JobProgressVO) {
    if let Some(row) = state
        .jobs
        .iter_mut()
        .find(|row| row.job_id == progress.job_id)
    {
        row.percent = Some(progress.percent);
        row.stage = Some(progress.stage.0.clone());
    }
}

/// Default the Pipeline tab's PSD path to the selected job's input (first load).
pub fn sync_pipeline_path(state: &mut InteractiveTuiState) {
    if !state.pipeline.psd_path.is_empty() {
        return;
    }
    let input = state.selected_job().map(|row| row.input_path.clone());
    if let Some(input) = input {
        state.pipeline.psd_path = input;
    }
}
