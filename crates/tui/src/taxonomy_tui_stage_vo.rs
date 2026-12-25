//! `psd-tui` — Pipeline stage row state and stage indices.
//!
//! A [`TuiStageState`] is exactly what the Pipeline tab draws for one row of
//! `PIPELINE_STAGES`; [`TuiStageIndexVO`] is the worker-report handle for that
//! row (a value object so the event layer stays primitive-free, AES401).

use crate::taxonomy_tui_outcome_vo::TuiDetailVO;

/// State of one pipeline stage row, in run order.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub enum TuiStageState {
    /// Not started in this run.
    #[default]
    Pending,
    /// A worker is running this stage.
    Running,
    /// The stage finished; carries the artifact path or summary line.
    Done(TuiDetailVO),
    /// The stage failed; carries the error text.
    Failed(TuiDetailVO),
}

impl TuiStageState {
    /// Build a finished stage row.
    #[must_use]
    pub fn done(summary: impl Into<String>) -> Self {
        Self::Done(TuiDetailVO::new(summary))
    }

    /// Build a failed stage row.
    #[must_use]
    pub fn failed(detail: impl Into<String>) -> Self {
        Self::Failed(TuiDetailVO::new(detail))
    }

    /// True while the stage is the one currently executing.
    #[must_use]
    pub const fn is_running(&self) -> bool {
        matches!(self, Self::Running)
    }
}

/// Zero-based index of a stage row inside `PIPELINE_STAGES`.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Default)]
pub struct TuiStageIndexVO(usize);

impl TuiStageIndexVO {
    /// Wrap a zero-based stage index.
    #[must_use]
    pub const fn new(index: usize) -> Self {
        Self(index)
    }

    /// The wrapped index, usable as a slice index.
    #[must_use]
    pub const fn get(self) -> usize {
        self.0
    }
}
