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

/// Shorten a long path in the middle so both ends stay readable.
///
/// Paths at or under `max_chars` are returned unchanged; `max_chars < 4` is
/// treated as "no budget" and also returns the path unchanged, because a middle
/// ellipsis needs room for at least one character on each side.
#[must_use]
pub fn display_path(path: &str, max_chars: usize) -> String {
    let count = path.chars().count();
    if count <= max_chars || max_chars < 4 {
        return path.to_string();
    }
    let keep = (max_chars - 1) / 2;
    let head: String = path.chars().take(keep).collect();
    let tail: String = path.chars().skip(count - keep).collect();
    format!("{head}…{tail}")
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
