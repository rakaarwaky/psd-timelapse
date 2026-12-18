//! Automatic motion-quality checks applied before a manifest is accepted.

use crate::taxonomy_animator_vo::MotionKeyframeVO;

/// Report continuity, finite-value, and settlement defects deterministically.
///
/// Mirrors Python `motion_quality_issues`:
/// - non-finite values,
/// - non-contiguous frames (each frame must be previous + 1),
/// - terminal velocity (last segment) more than 35% of peak,
/// - acceleration discontinuity: max |Δspeed| more than 125% of peak speed.
#[must_use]
pub fn motion_quality_issues(keyframes: &[MotionKeyframeVO]) -> Vec<String> {
    if keyframes.is_empty() {
        return Vec::new();
    }
    let mut issues: Vec<String> = Vec::new();

    if keyframes
        .iter()
        .any(|item| !(item.x.is_finite() && item.y.is_finite() && item.opacity.is_finite()))
    {
        issues.push("motion contains non-finite values".to_owned());
    }

    let contiguous = keyframes
        .windows(2)
        .all(|pair| pair[1].frame == pair[0].frame + 1);
    if !contiguous {
        issues.push("motion frames are not contiguous".to_owned());
    }

    let speeds: Vec<f64> = keyframes
        .windows(2)
        .map(|pair| (pair[1].x - pair[0].x).hypot(pair[1].y - pair[0].y))
        .collect();

    if speeds.len() >= 2 {
        let peak = speeds.iter().copied().fold(f64::NEG_INFINITY, f64::max);
        if peak > 1e-6 && speeds.last().copied().unwrap_or(0.0) > peak * 0.35 {
            issues.push("terminal velocity is too high for a clean settlement".to_owned());
        }
        let accelerations: Vec<f64> = speeds
            .windows(2)
            .map(|pair| (pair[1] - pair[0]).abs())
            .collect();
        if !accelerations.is_empty()
            && peak > 1e-6
            && accelerations.iter().copied().fold(0.0, f64::max) > peak * 1.25
        {
            issues.push("motion acceleration contains a visible discontinuity".to_owned());
        }
    }

    issues
}
