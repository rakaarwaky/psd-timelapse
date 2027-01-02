//! `psd-tui` — Intents: what a key press asks the world to do.
//!
//! `handle_key` returns one of these and never executes it. The session
//! controller is the only caller of `execute_intent`, so the key map stays pure
//! and every effect has exactly one entry point (DS-TUI-008).

use psd_job::taxonomy_job_vo::{JobId, RenderFormatVO};

/// An effect requested by `handle_key`.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub enum TuiIntent {
    /// Nothing to do.
    #[default]
    None,
    /// Leave the TUI.
    Quit,
    /// Re-read the job list (`job list`) and poll the selected job's status.
    RefreshJobs,
    /// Run `job render` for this job and format on a worker thread.
    RenderJob {
        /// Job to render.
        job_id: JobId,
        /// Output format chosen in the render dialog.
        format: RenderFormatVO,
    },
    /// Run `job cancel` for this job.
    CancelJob {
        /// Job to cancel.
        job_id: JobId,
    },
    /// Validate the PSD, then run `job run`.
    NewJob {
        /// PSD path typed in the new-job dialog.
        input: String,
    },
    /// Run the three pipeline stages against this PSD on a worker thread.
    RunPipeline {
        /// PSD path typed in the Pipeline tab.
        psd_path: String,
    },
    /// Run `init` (`.gitignore` entry plus the `.psd` link).
    RunInit,
}

impl TuiIntent {
    /// True when executing this intent starts background work.
    #[must_use]
    pub const fn starts_worker(&self) -> bool {
        matches!(
            self,
            Self::NewJob { .. } | Self::RenderJob { .. } | Self::RunPipeline { .. }
        )
    }

    /// True when executing this intent contacts at least one aggregate.
    #[must_use]
    pub const fn has_effect(&self) -> bool {
        !matches!(self, Self::None)
    }
}
