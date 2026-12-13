//! Shot-boundary opacity fade for persistent background layers.
//!
//! A persistent background (`animation_type: none`, spanning the whole video)
//! sits behind animated artwork. At each shot boundary — the frame where the
//! first artwork layer becomes visible — the background's UI-mockup texture is
//! the only visible content for one frame, producing a hard 1-frame pop. This
//! utility generates a contiguous opacity-dip keyframe sequence that turns that
//! pop into a short crossfade.

use std::collections::BTreeSet;

use psd_scripting::ScriptingManifest;

use crate::taxonomy_animator_constant::{
    ANIMATION_TYPE_BRUSH, ANIMATION_TYPE_DRAG, BG_FADE_OPACITY, BG_FADE_SPAN,
};
use crate::taxonomy_animator_vo::MotionKeyframeVO;

const ANIMATED_TYPES: [&str; 2] = [ANIMATION_TYPE_BRUSH, ANIMATION_TYPE_DRAG];

/// Return opacity-dip keyframes for a persistent background layer.
///
/// Returns an empty vector when the layer is not a persistent background
/// (`full_start > 0` or `full_end < total_frames - 1`), when no animated
/// shot-boundary frames exist, or when the layer has no animated siblings.
#[must_use]
pub fn generate_bg_fade_keyframes(
    manifest: &ScriptingManifest,
    layer_id: &str,
    full_start: i64,
    full_end: i64,
) -> Vec<MotionKeyframeVO> {
    // A persistent background starts at frame 0 and extends to (or past) the
    // last frame of the video. The visible_range end may be inclusive of the
    // last frame index or one past it, so accept both.
    let total_frames = i64::try_from(manifest.total_frames).unwrap_or(i64::MAX);
    let persistent = full_start == 0 && full_end >= total_frames - 1;
    if !persistent {
        return Vec::new();
    }

    let mut boundaries: BTreeSet<i64> = BTreeSet::new();
    for other in &manifest.layers {
        if other.id == layer_id {
            continue;
        }
        if ANIMATED_TYPES.contains(&other.animation_type.as_str()) {
            let (start, _end) = (
                i64::try_from(other.visible_range.0).ok(),
                i64::try_from(other.visible_range.1).ok(),
            );
            if let Some(start) = start
                && start > 0
            {
                boundaries.insert(start);
            }
        }
    }

    if boundaries.is_empty() {
        return Vec::new();
    }

    let mut keyframes: Vec<MotionKeyframeVO> = Vec::new();
    for frame in full_start..=full_end {
        // Nearest boundary, considering both sides: the dip is symmetric
        // around the boundary so the boundary frame itself and the frames
        // just after it are the dark crossfade, not just the lead-in.
        let mut nearest: Option<i64> = None;
        for boundary in &boundaries {
            let distance = (frame - boundary).abs();
            if distance <= BG_FADE_SPAN
                && nearest.is_none_or(|current| distance < (frame - current).abs())
            {
                nearest = Some(*boundary);
            }
        }
        let opacity = match nearest {
            None => 1.0,
            Some(boundary) => {
                let distance = (frame - boundary).abs();
                // Linear ease: BG_FADE_OPACITY at the boundary frame (dist=0),
                // 1.0 at the span edge (dist=SPAN).
                let frac = (distance as f64 / BG_FADE_SPAN as f64).min(1.0);
                BG_FADE_OPACITY + (1.0 - BG_FADE_OPACITY) * frac
            }
        };
        keyframes.push(MotionKeyframeVO::new(frame, 0.0, 0.0, opacity));
    }

    keyframes
}
