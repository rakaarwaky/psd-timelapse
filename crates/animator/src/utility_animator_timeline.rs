//! Timeline frame-range calculations shared across Animator capabilities.

/// Compute the active animation (reveal) frame range.
///
/// The reveal ends at `full_end - clip_duration * fps`, clamped so it never
/// precedes `full_start`. The clip-mask hold occupies the tail of the full
/// range.
///
/// A clip mask at least as long as the reveal window would collapse that
/// window to its first frame and delete the intended tail, so the clip is
/// clamped to `total_span - 1` frames instead.
///
/// Returns `(reveal_start, reveal_end, clamped)` inclusive frame numbers and
/// whether the clip mask was clamped. The log-once decision stays with the
/// caller (the capability), keeping this utility stateless.
#[must_use]
pub fn compute_reveal_frame_range(
    full_start: i64,
    full_end: i64,
    clip_duration: f64,
    fps: f64,
) -> (i64, i64, bool) {
    let mut clip_frame_count = (clip_duration * fps).round() as i64;
    let total_span = full_end - full_start;
    let mut clamped = false;
    if total_span >= 1 && clip_frame_count >= total_span {
        clip_frame_count = total_span - 1;
        clamped = true;
    }
    let reveal_end = (full_end - clip_frame_count).max(full_start);
    (full_start, reveal_end, clamped)
}
