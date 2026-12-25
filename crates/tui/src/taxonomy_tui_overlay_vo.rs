//! `psd-tui` — Modal overlays (dialogs) covering the active tab.
//!
//! Dialogs are data, not code paths: `handle_key` swaps one variant in and the
//! renderer draws whatever is there (DS-TUI-007). Every destructive action goes
//! through a confirm variant, so no keystroke can cancel a job or abandon a
//! render by accident.

use psd_job::taxonomy_job_vo::{JobId, RenderFormatVO};

/// Text-entry state of the New job dialog.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub struct NewJobOverlay {
    /// Path being typed; starts empty so the operator can paste or type.
    pub input: String,
    /// Cursor position as a character index into `input`.
    pub cursor: usize,
    /// Validation or aggregate error shown inside the dialog.
    pub error: Option<String>,
}

impl NewJobOverlay {
    /// Reopen the dialog with a path and the reason it was rejected.
    #[must_use]
    pub fn with_error(input: impl Into<String>, message: impl Into<String>) -> Self {
        let input = input.into();
        Self {
            cursor: input.chars().count(),
            input,
            error: Some(message.into()),
        }
    }
}

/// Render dialog: pick the output format, then start `job render`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct RenderJobOverlay {
    /// Job being rendered.
    pub job_id: JobId,
    /// Short job handle shown in the dialog title.
    pub short_id: String,
    /// Selected format; `Tab`/`←`/`→` toggle it.
    pub format: RenderFormatVO,
}

/// Destructive-action gate before `job cancel`.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ConfirmCancelOverlay {
    /// Job being cancelled.
    pub job_id: JobId,
    /// Short job handle shown in the dialog title.
    pub short_id: String,
}

/// The modal currently covering the screen, if any.
#[derive(Debug, Clone, PartialEq, Eq, Default)]
pub enum TuiOverlay {
    /// No modal: keys reach the active tab.
    #[default]
    None,
    /// New job dialog: type a PSD path, `Enter` queues it.
    NewJob(NewJobOverlay),
    /// Render dialog: confirm the job and toggle the output format.
    RenderJob(RenderJobOverlay),
    /// Confirm dialog for `job cancel`.
    ConfirmCancel(ConfirmCancelOverlay),
    /// Confirm dialog shown when quitting with a worker in flight.
    ConfirmQuit,
}
