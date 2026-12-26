//! Mask-reveal direction helper shared by compositor utility and capability layers.
//!
//! `sweep_runs_forward` determines whether a mask-reveal sweep runs in the
//! forward direction (top→bottom or left→right) or the reverse direction
//! (bottom→top or right→left), based on the motion keyframe span.
//!
//! This module sits in the utility layer so both the shared
//! `utility_effectcraft_runner` helpers and the `capabilities_compositor_mask_reveal`
//! capability can use it without creating a forbidden capability→utility
//! import cycle (AES201/AES205).

use crate::taxonomy_compositor_vo::{MotionKeyframeVO, SweepAxis};

/// Whether the sweep runs "forward" along the sweep axis — top→bottom for
/// Vertical, left→right for Horizontal — derived from the motion keyframes'
/// first and last positions. A reverse sweep runs bottom→top / right→left.
#[must_use]
pub fn sweep_runs_forward(sweep_axis: &SweepAxis, motion_kfs: &[MotionKeyframeVO]) -> bool {
    match (motion_kfs.first(), motion_kfs.last()) {
        (Some(first), Some(last)) => match sweep_axis {
            SweepAxis::Vertical => last.y >= first.y,
            SweepAxis::Horizontal => last.x >= first.x,
        },
        _ => true,
    }
}
