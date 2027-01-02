//! `psd-tui` — One row of the Jobs tab.
//!
//! A row is the join of two aggregates: everything `job list` reports, plus the
//! `percent`/`stage` fields a later `job status` poll folds in (DS-TUI-004).
//! Keeping the merge in the row means the list never renders a half-updated
//! job: either the row kept its last telemetry or it has none.

use psd_job::taxonomy_job_vo::{JobId, JobListItemVO, JobStatusVO};

use crate::taxonomy_tui_constant::SHORT_JOB_ID_LEN;

/// One row of the Jobs tab.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct TuiJobRow {
    /// Full job identifier (the UUID `job render|status|cancel` take).
    pub job_id: JobId,
    /// Lifecycle status as reported by `job list`.
    pub status: JobStatusVO,
    /// Input PSD path.
    pub input_path: String,
    /// Output path (an MP4 file, or a frames directory for a png-sequence).
    pub output_path: String,
    /// Last known progress percent from a `job status` poll, if any.
    pub percent: Option<u8>,
    /// Last known pipeline stage label from a `job status` poll, if any.
    pub stage: Option<String>,
}

impl TuiJobRow {
    /// Build a row from one `job list` entry; telemetry starts empty.
    #[must_use]
    pub fn from_item(item: JobListItemVO) -> Self {
        Self {
            job_id: item.job_id,
            status: item.status,
            input_path: item.input_path.0,
            output_path: item.output_path.0,
            percent: None,
            stage: None,
        }
    }

    /// Short handle drawn in the list; the full id stays in the detail pane.
    #[must_use]
    pub fn short_id(&self) -> String {
        self.job_id
            .to_string()
            .chars()
            .take(SHORT_JOB_ID_LEN)
            .collect()
    }

    /// True when `job render` can accept this job (queued, failed, or cancelled jobs can).
    #[must_use]
    pub const fn is_renderable(&self) -> bool {
        matches!(
            self.status,
            JobStatusVO::Queued | JobStatusVO::Failed | JobStatusVO::Cancelled
        )
    }

    /// True when `job cancel` can accept this job (queued or running).
    #[must_use]
    pub const fn is_cancellable(&self) -> bool {
        matches!(self.status, JobStatusVO::Queued | JobStatusVO::Running)
    }

    /// Progress percent to draw: explicit telemetry, or 100 for a completed job.
    #[must_use]
    pub fn display_percent(&self) -> u8 {
        match self.percent {
            Some(percent) => percent,
            None if matches!(self.status, JobStatusVO::Completed) => 100,
            None => 0,
        }
    }
}
