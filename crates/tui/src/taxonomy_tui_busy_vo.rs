//! `psd-tui` — The busy marker: which background worker is in flight.
//!
//! At most one worker runs at a time (DS-TUI-012), so the marker is a single
//! value instead of a set. The renderer shows a spinner plus this label, and
//! `q` asks for confirmation whenever the marker is not idle.

use psd_job::taxonomy_job_vo::JobId;

/// Background work currently owned by a worker thread.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub enum TuiBusy {
    /// No worker in flight.
    #[default]
    Idle,
    /// A `job render` worker is running for this job.
    Rendering {
        /// Job being rendered.
        job_id: JobId,
        /// Short handle shown next to the spinner.
        short_id: String,
    },
    /// Preparing a new job scene.
    Preparing,
    /// A pipeline worker is running the three debug stages.
    Pipeline,
}

impl TuiBusy {
    /// True when no worker is in flight.
    #[must_use]
    pub const fn is_idle(&self) -> bool {
        matches!(self, TuiBusy::Idle)
    }

    /// Spinner label, or `None` while idle.
    #[must_use]
    pub fn label(&self) -> Option<String> {
        match self {
            TuiBusy::Idle => None,
            TuiBusy::Rendering { short_id, .. } => Some(format!("rendering {short_id}")),
            TuiBusy::Preparing => Some("preparing job".to_string()),
            TuiBusy::Pipeline => Some("running pipeline stages".to_string()),
        }
    }
}
