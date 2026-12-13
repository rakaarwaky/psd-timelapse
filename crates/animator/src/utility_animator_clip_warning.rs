//! Log-once reporting for reveal windows whose clip mask is clamped.

use std::sync::atomic::{AtomicBool, Ordering};

static CLIP_CLAMP_WARNED: AtomicBool = AtomicBool::new(false);

/// Report the first collapsed clip mask; repeats would only add noise.
///
/// The latch is process-wide on purpose: the same clamped mask recurs on
/// every layer of a re-run, and the first report already carries the cause.
pub fn warn_clip_clamped(full_start: i64, full_end: i64, clip_duration: f64, fps: f64) {
    if CLIP_CLAMP_WARNED.swap(true, Ordering::SeqCst) {
        return;
    }
    tracing::warn!(
        "Clip mask {clip_duration:.3}s at {fps:.1} fps is at least as long as the reveal window \
         frames {full_start}-{full_end}; clamping the hold so the reveal keeps its tail."
    );
}

/// Reset the log-once latch (test seam; production never calls this).
pub fn reset_clip_clamp_warning() {
    CLIP_CLAMP_WARNED.store(false, Ordering::SeqCst);
}

/// Return whether the log-once latch has already fired (test seam).
#[must_use]
pub fn clip_clamp_has_warned() -> bool {
    CLIP_CLAMP_WARNED.load(Ordering::SeqCst)
}
