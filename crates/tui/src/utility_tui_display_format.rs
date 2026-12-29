//! `psd-tui` — Pure display formatting for job rows, paths, and progress.
//!
//! AES404: stateless free functions only. Everything here takes value objects
//! and returns `String`s, so the renderer and the key controller can share the
//! exact same labels without either owning state.

use std::path::Path;

use psd_job::taxonomy_job_vo::{JobId, JobStatusVO};

use crate::taxonomy_tui_constant::SHORT_JOB_ID_LEN;

/// Status glyph: every state carries a glyph *and* a word, never colour alone.
#[must_use]
pub const fn status_glyph(status: JobStatusVO) -> &'static str {
    match status {
        JobStatusVO::Queued => "○",
        JobStatusVO::Running => "●",
        JobStatusVO::Completed => "✓",
        JobStatusVO::Failed => "✗",
        JobStatusVO::Cancelled => "⊘",
    }
}

/// A `█░` progress bar of `width` cells for `percent` (clamped to 0..=100).
#[must_use]
pub fn progress_bar(percent: u8, width: usize) -> String {
    let clamped = usize::from(percent.min(100));
    let filled = clamped * width / 100;
    format!("{}{}", "█".repeat(filled), "░".repeat(width - filled))
}

/// First [`SHORT_JOB_ID_LEN`] characters of a job id (display shorthand only).
#[must_use]
pub fn short_job_id(job_id: &JobId) -> String {
    job_id.to_string().chars().take(SHORT_JOB_ID_LEN).collect()
}

/// File-name portion of a path, falling back to the whole path.
#[must_use]
pub fn file_label(path: &str) -> String {
    Path::new(path).file_name().map_or_else(
        || path.to_string(),
        |name| name.to_string_lossy().into_owned(),
    )
}

/// Split `input` at the cursor: text before, the char under the cursor, text after.
#[must_use]
pub fn split_at_cursor(input: &str, cursor: usize) -> (String, Option<char>, String) {
    let mut chars = input.chars();
    let before: String = chars.by_ref().take(cursor).collect();
    let at = chars.next();
    let after: String = chars.collect();
    (before, at, after)
}
