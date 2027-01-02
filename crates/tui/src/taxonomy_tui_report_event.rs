//! `psd-tui` — Worker reports: what a background thread sends back.
//!
//! A worker owns an aggregate call and returns exactly one of these messages on
//! the report channel; `apply_worker_report` folds it into the state. Payloads
//! are value objects, never primitives (AES401), so the event layer cannot drift
//! into carrying ad-hoc error strings.

use psd_job::taxonomy_job_vo::JobId;

use crate::taxonomy_tui_outcome_vo::{TuiDetailVO, TuiRunOutcomeVO, TuiStepOutcomeVO};
use crate::taxonomy_tui_stage_vo::TuiStageIndexVO;

/// Messages a worker thread sends back to the event loop.
#[derive(Debug, Clone, PartialEq, Eq)]
pub enum TuiWorkerReport {
    /// A new job scene was prepared, or failed.
    JobPrepared {
        /// Input path retained for retry.
        input: TuiDetailVO,
        /// Job id on success, or error text.
        result: Result<JobId, TuiDetailVO>,
    },
    /// A `job render` worker finished.
    RenderFinished {
        /// Job that was rendered.
        job_id: JobId,
        /// Output path on success, or the error text.
        outcome: TuiStepOutcomeVO,
    },
    /// One pipeline stage finished (stages report in order 0, 1, 2).
    StageFinished {
        /// Row of `PIPELINE_STAGES` this stage belongs to.
        index: TuiStageIndexVO,
        /// Artifact path on success, or the error text.
        outcome: TuiStepOutcomeVO,
    },
    /// The pipeline worker finished (after the last stage, or on the first failure).
    PipelineFinished {
        /// Whether every stage succeeded.
        outcome: TuiRunOutcomeVO,
    },
}

impl TuiWorkerReport {
    /// True when this report ends the worker, freeing the busy marker.
    #[must_use]
    pub const fn closes_worker(&self) -> bool {
        matches!(
            self,
            TuiWorkerReport::JobPrepared { .. }
                | TuiWorkerReport::RenderFinished { .. }
                | TuiWorkerReport::PipelineFinished { .. }
        )
    }
}
