//! Shared lead-in keyframe generation for brush and drag reveal paths.
//!
//! Both the brush and drag capabilities emit a lead-in keyframe one frame
//! before the reveal window starts, so the compositor's frame-1 sampling
//! reads the spawn as a glide-in rather than a teleport. This helper
//! centralises that logic so the two capabilities share a single source.

use crate::taxonomy_animator_constant::LEADIN_FRAME_OPACITY;
use crate::taxonomy_animator_vo::{
    BrushKeyframeVO, DragKeyframeVO, FrameRangeVO, MotionKeyframeVO,
};

/// Emit the lead-in motion keyframe, or `None` when the window starts at 0.
#[must_use]
pub fn build_lead_in_motion_keyframe(
    frame_range: &FrameRangeVO,
    x: f64,
    y: f64,
) -> Option<MotionKeyframeVO> {
    if frame_range.start.value <= 0 {
        return None;
    }
    Some(MotionKeyframeVO::new(
        frame_range.start.value - 1,
        x,
        y,
        LEADIN_FRAME_OPACITY,
    ))
}

/// Emit the lead-in brush keyframe, or `None` when the window starts at 0.
///
/// `x`/`y` are kept in the signature for API symmetry with
/// `build_lead_in_motion_keyframe` / `build_lead_in_drag_keyframe`; brush
/// keyframes carry pressure, size, and opacity, not a position.
#[must_use]
pub fn build_lead_in_brush_keyframe(
    frame_range: &FrameRangeVO,
    _x: f64,
    _y: f64,
    size: f64,
) -> Option<BrushKeyframeVO> {
    if frame_range.start.value <= 0 {
        return None;
    }
    Some(BrushKeyframeVO::new(
        frame_range.start.value - 1,
        0.0,
        size,
        LEADIN_FRAME_OPACITY,
    ))
}

/// Emit the lead-in drag keyframe, or `None` when the window starts at 0.
#[must_use]
pub fn build_lead_in_drag_keyframe(
    frame_range: &FrameRangeVO,
    x: f64,
    y: f64,
) -> Option<DragKeyframeVO> {
    if frame_range.start.value <= 0 {
        return None;
    }
    Some(DragKeyframeVO::new(frame_range.start.value - 1, x, y))
}
