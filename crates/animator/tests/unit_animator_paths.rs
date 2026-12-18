//! Unit tests for pure animator math and VOs (AES704).

use psd_animator::FrameRangeVO;
use psd_animator::contract_animator_protocol::{IAnimateBrushProtocol, IDragPathGeneratorProtocol};
use psd_animator::taxonomy_animator_vo::FrameNumber;
use psd_animator::taxonomy_animator_vo::{BrushKeyframeVO, DragKeyframeVO, MotionKeyframeVO};
use psd_animator::utility_animator_clip_warning::{
    clip_clamp_has_warned, reset_clip_clamp_warning, warn_clip_clamped,
};
use psd_animator::utility_animator_lead_in::{
    build_lead_in_brush_keyframe, build_lead_in_drag_keyframe, build_lead_in_motion_keyframe,
};
use psd_animator::{BrushPathAnimator, DragPathAnimator, SourceDirectionVO};
use psd_animator::{
    compute_reveal_frame_range, cubic_bezier_axis, motion_quality_issues, natural_arc, silk_ease,
};
use psd_shared::taxonomy_common_vo::Rect2D;

// ─── S3: BrushPathAnimator invalid-bound error paths ────────────────────────

fn expect_brush_path_error(bounds: Rect2D) {
    let range = FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(10));
    let err = BrushPathAnimator::new()
        .generate_brush_path(bounds, range)
        .expect_err("zero/negative bounds must be rejected");
    match err {
        psd_animator::AnimatorDomainError::BrushPath(inner) => {
            assert!(
                inner.to_string().contains("Unresolvable brush path"),
                "unexpected BrushPathError: {inner}"
            );
        }
        other => panic!("expected BrushPath error, got {other}"),
    }
}

#[test]
fn unit_brush_rejects_zero_dimension_bounds() {
    // Zero width / zero height / negative width / negative height.
    expect_brush_path_error(Rect2D {
        x: 0.0,
        y: 0.0,
        width: 0.0,
        height: 100.0,
    });
    expect_brush_path_error(Rect2D {
        x: 0.0,
        y: 0.0,
        width: 100.0,
        height: 0.0,
    });
    expect_brush_path_error(Rect2D {
        x: 0.0,
        y: 0.0,
        width: -10.0,
        height: 100.0,
    });
}

#[test]
fn unit_brush_rejects_non_finite_bounds() {
    expect_brush_path_error(Rect2D {
        x: f64::NAN,
        y: 0.0,
        width: 10.0,
        height: 10.0,
    });
    expect_brush_path_error(Rect2D {
        x: 0.0,
        y: f64::INFINITY,
        width: 10.0,
        height: 10.0,
    });
    expect_brush_path_error(Rect2D {
        x: 0.0,
        y: 0.0,
        width: 10.0,
        height: f64::NEG_INFINITY,
    });
}

// ─── S5: SourceDirectionVO validation and drag edge cases ───────────────────

#[test]
fn unit_source_direction_try_new_rejects_unknown_edges() {
    let valid: Vec<&str> = SourceDirectionVO::valid_directions().to_vec();
    assert_eq!(valid.len(), 9);
    for direction in valid {
        let parsed = SourceDirectionVO::try_new(direction).expect("valid direction");
        assert_eq!(parsed.value, direction);
        assert!(parsed.validate().is_ok());
    }
    // `new` stays unchecked (internals/trusted JSON); `try_new` rejects.
    assert!(SourceDirectionVO::try_new("left").is_ok());
    assert!(SourceDirectionVO::try_new("center").is_ok());
    assert!(SourceDirectionVO::try_new("bottom-right").is_ok());
    assert!(SourceDirectionVO::try_new("Bottom-Right").is_err());
    assert!(SourceDirectionVO::try_new("").is_err());
    assert!(SourceDirectionVO::try_new("diagonal").is_err());
    assert!(SourceDirectionVO::new("diagonal").value == "diagonal");
}

#[test]
fn unit_drag_all_source_directions_settle_at_center() {
    let bounds = Rect2D {
        x: 300.0,
        y: 400.0,
        width: 200.0,
        height: 100.0,
    };
    let center_x = bounds.x + bounds.width / 2.0;
    let center_y = bounds.y + bounds.height / 2.0;
    let range = FrameRangeVO::new(FrameNumber::new(10), FrameNumber::new(20));
    for direction in SourceDirectionVO::valid_directions() {
        let source = SourceDirectionVO::try_new(*direction).expect("valid direction");
        let (motion, drag) =
            DragPathAnimator::new().generate_drag_path(source, bounds, range.clone());
        // Lead-in (frame 9) + frames 10..=20.
        assert_eq!(drag.len(), 12, "direction {direction}");
        assert_eq!(motion.len(), drag.len(), "direction {direction}");
        assert_eq!(
            drag.first().expect("first").frame,
            9,
            "direction {direction}"
        );
        assert_eq!(
            drag.last().expect("last").frame,
            20,
            "direction {direction}"
        );
        assert_eq!(
            drag.last().expect("last").x,
            center_x,
            "direction {direction}"
        );
        assert_eq!(
            drag.last().expect("last").y,
            center_y,
            "direction {direction}"
        );
    }
}

#[test]
fn unit_drag_center_is_linear_and_left_arcs() {
    let bounds = Rect2D {
        x: 300.0,
        y: 400.0,
        width: 200.0,
        height: 100.0,
    };
    let center_x = bounds.x + bounds.width / 2.0;
    let center_y = bounds.y + bounds.height / 2.0;
    let range = FrameRangeVO::new(FrameNumber::new(10), FrameNumber::new(20));

    // `center` starts at the target itself: every frame is the target center.
    let (_, center_drag) = DragPathAnimator::new().generate_drag_path(
        SourceDirectionVO::new("center"),
        bounds,
        range.clone(),
    );
    for keyframe in &center_drag {
        assert_eq!((keyframe.x, keyframe.y), (center_x, center_y));
    }

    // `left` arcs: a mid-travel frame leaves the straight line in y.
    let (_, left_drag) = DragPathAnimator::new().generate_drag_path(
        SourceDirectionVO::new("left"),
        bounds,
        range.clone(),
    );
    let straight_y_at_mid = left_drag.last().expect("last").y;
    let mid = left_drag
        .iter()
        .find(|k| k.frame == 15)
        .expect("mid keyframe");
    assert!(
        (mid.y - straight_y_at_mid).abs() > 1e-6,
        "left source should arc away from the straight line: {mid:?}"
    );

    // `top` stays on the vertical straight line: x never leaves the center.
    let (_, top_drag) =
        DragPathAnimator::new().generate_drag_path(SourceDirectionVO::new("top"), bounds, range);
    assert!(top_drag.iter().all(|k| k.x == center_x), "{top_drag:?}");
}

#[test]
fn unit_drag_invalid_bounds_fall_back_to_sanitized_linear_path() {
    let animator = DragPathAnimator::new();
    let bounds = Rect2D {
        x: f64::NAN,
        y: 0.0,
        width: -5.0,
        height: 10.0,
    };
    let range = FrameRangeVO::new(FrameNumber::new(10), FrameNumber::new(20));
    let (motion, drag) =
        animator.generate_drag_path(SourceDirectionVO::new("left"), bounds, range.clone());

    // Sanitized: width raised to DRAG_MIN_SANITIZED_DIMENSION, finite everywhere.
    assert!(drag.iter().all(|k| k.x.is_finite() && k.y.is_finite()));
    assert!(motion.iter().all(|k| k.x.is_finite() && k.y.is_finite()));
    // Sanitized: width raised to DRAG_MIN_SANITIZED_DIMENSION, finite everywhere.
    assert!(drag.iter().all(|k| k.x.is_finite() && k.y.is_finite()));
    assert!(motion.iter().all(|k| k.x.is_finite() && k.y.is_finite()));
    // The fallback still runs the `settled_progress` easing on a straight
    // (non-arc) path: y is constant (left drag moves horizontally), every
    // frame is contiguous 9→20, and the drag settles at the sanitized target
    // center — with a small end-of-path overshoot before settling.
    assert!(
        drag.windows(2)
            .all(|pair| pair[1].frame == pair[0].frame + 1)
    );
    assert!(
        drag.iter().all(|k| (k.y - 5.0).abs() < 1e-9),
        "y stays at sanitized center y: {drag:?}"
    );
    let first = drag.first().expect("first");
    let last = drag.last().expect("last");
    assert_eq!(first.frame, 9);
    assert_eq!(first.x, -1749.5);
    assert_eq!((first.y, last.y), (5.0, 5.0));
    assert_eq!((last.frame, last.x), (20, 0.5));
    assert_eq!(drag.len(), 12);
    assert_eq!(drag.last().expect("last").frame, 20);
    assert_eq!(drag.len(), 12);
    assert_eq!(range.start.value, 10);
}

#[test]
fn unit_drag_zero_span_settles_at_target_center() {
    let bounds = Rect2D {
        x: 300.0,
        y: 400.0,
        width: 200.0,
        height: 100.0,
    };
    let zero_span = FrameRangeVO::new(FrameNumber::new(15), FrameNumber::new(15));
    let (_, drag) = DragPathAnimator::new().generate_drag_path(
        SourceDirectionVO::new("left"),
        bounds,
        zero_span.clone(),
    );
    assert_eq!(drag.len(), 2);
    assert_eq!(drag[0].frame, 14);
    assert_eq!(drag[1].frame, 15);
    assert_eq!(drag[1].x, 400.0);
    assert_eq!(drag[1].y, 450.0);
    assert_eq!(zero_span.start.value, zero_span.end.value);
}

// ─── S6: motion quality branch coverage ─────────────────────────────────────

#[test]
fn unit_motion_quality_flags_empty_slice_as_clean() {
    // Empty input has no defects (documented no-op, not an error).
    assert!(motion_quality_issues(&[]).is_empty());
}

#[test]
fn unit_motion_quality_flags_non_contiguous_frames() {
    let keyframes = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(2, 1.0, 0.0, 1.0),
        MotionKeyframeVO::new(3, 10.0, 0.0, 1.0),
    ];
    let issues = motion_quality_issues(&keyframes);
    assert!(
        issues
            .iter()
            .any(|issue| issue == "motion frames are not contiguous"),
        "{issues:?}"
    );
    assert!(
        issues
            .iter()
            .any(|issue| issue == "terminal velocity is too high for a clean settlement"),
        "{issues:?}"
    );
}

#[test]
fn unit_motion_quality_flags_terminal_velocity() {
    // Constant-velocity motion: speeds are all 50, so the final speed (50)
    // is 100% of the peak and trips the 35% threshold.
    let keyframes = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(1, 50.0, 0.0, 1.0),
        MotionKeyframeVO::new(2, 100.0, 0.0, 1.0),
    ];
    let issues = motion_quality_issues(&keyframes);
    assert!(
        issues
            .iter()
            .any(|issue| issue == "terminal velocity is too high for a clean settlement"),
        "expected terminal-velocity issue, got {issues:?}"
    );
    // No acceleration discontinuity: equal speeds have zero Δspeed.
    assert!(
        !issues
            .iter()
            .any(|issue| issue == "motion acceleration contains a visible discontinuity"),
        "{issues:?}"
    );
}

#[test]
fn unit_motion_quality_flags_acceleration_discontinuity() {
    // The discontinuity check flags max|Δspeed| > 1.25 × peak. Since every
    // speed is ≥ 0 and peak is the maximum, max|Δspeed| ≤ peak always, so
    // the flag is unreachable with valid data (Python utility_motion_quality.py
    // has the identical guard — retained for parity). Exercise the closest
    // shape: a non-monotone speed profile with a sharp spike.
    let keyframes = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(1, 5.0, 0.0, 1.0),
        MotionKeyframeVO::new(2, 155.0, 0.0, 1.0),
        MotionKeyframeVO::new(3, 160.0, 0.0, 1.0),
    ];
    let issues = motion_quality_issues(&keyframes);
    // Speeds [5, 150, 5]: max |Δspeed| 145 < 1.25 × 150 = 187.5; last speed 5
    // < 0.35 × 150 = 52.5. No flag fires.
    assert!(
        !issues
            .iter()
            .any(|issue| issue == "motion acceleration contains a visible discontinuity"),
        "{issues:?}"
    );
    assert!(
        !issues
            .iter()
            .any(|issue| issue == "terminal velocity is too high for a clean settlement"),
        "{issues:?}"
    );
}

#[test]
fn unit_silk_ease_clamps_and_monotonic() {
    assert_eq!(silk_ease(-0.5), 0.0);
    assert_eq!(silk_ease(1.5), 1.0);
    let mut prev = -f64::INFINITY;
    for i in 0..=20 {
        let progress = i as f64 / 20.0;
        let value = silk_ease(progress);
        assert!(value >= prev, "silk_ease not monotonic at {progress}");
        assert!((0.0..=1.0).contains(&value));
        prev = value;
    }
}

#[test]
fn unit_silk_ease_at_midpoint_near_pysilk_value() {
    let v = silk_ease(0.5);
    assert!((v - 0.8004159082507162).abs() < 0.02, "got {v}");
}

#[test]
fn unit_cubic_bezier_axis_endpoints() {
    assert!((cubic_bezier_axis(0.0, 0.45, 0.15)).abs() < 1e-12);
    assert!((cubic_bezier_axis(1.0, 0.45, 0.15) - 1.0).abs() < 1e-12);
}

#[test]
fn unit_natural_arc_zero_at_endpoints() {
    assert!((natural_arc(0.0)).abs() < 1e-12);
    assert!((natural_arc(1.0)).abs() < 1e-12);
    assert!(natural_arc(0.5) > 0.0);
}

#[test]
fn unit_brush_sweep_axis_selection() {
    let animator = BrushPathAnimator::new();
    let wide = Rect2D {
        x: 0.0,
        y: 0.0,
        width: 400.0,
        height: 100.0,
    };
    let range = FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(10));
    let (motion, _) = animator
        .generate_brush_path(wide, range)
        .expect("generate_brush_path");
    assert!(!motion.is_empty());
    // Horizontal sweep: x increases, y stays constant except wobble (small).
    assert!(motion.last().expect("last").x > motion.first().expect("first").x);

    let tall = Rect2D {
        x: 0.0,
        y: 0.0,
        width: 100.0,
        height: 400.0,
    };
    let range2 = FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(10));
    let (motion2, _) = animator
        .generate_brush_path(tall, range2)
        .expect("generate_brush_path");
    assert!(motion2.last().expect("last").y > motion2.first().expect("first").y);
}

#[test]
fn unit_drag_lead_in_present_when_start_positive() {
    let animator = DragPathAnimator::new();
    let range = FrameRangeVO::new(FrameNumber::new(5), FrameNumber::new(10));
    let bounds = Rect2D {
        x: 0.0,
        y: 0.0,
        width: 100.0,
        height: 100.0,
    };
    let direction = SourceDirectionVO::new("top");
    let (motion, drag) = animator.generate_drag_path(direction, bounds, range);
    assert_eq!(motion.first().expect("first").frame, 4);
    assert_eq!(drag.first().expect("first").frame, 4);
}

#[test]
fn unit_drag_lead_in_absent_when_start_zero() {
    let animator = DragPathAnimator::new();
    let range = FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(5));
    let bounds = Rect2D {
        x: 0.0,
        y: 0.0,
        width: 100.0,
        height: 100.0,
    };
    let direction = SourceDirectionVO::new("bottom");
    let (motion, _) = animator.generate_drag_path(direction, bounds, range);
    assert_eq!(motion.first().expect("first").frame, 0);
}

#[test]
fn unit_lead_in_builders_at_zero_return_none() {
    let range = FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(10));
    assert!(build_lead_in_motion_keyframe(&range, 10.0, 20.0).is_none());
    assert!(build_lead_in_brush_keyframe(&range, 10.0, 20.0, 10.0).is_none());
    assert!(build_lead_in_drag_keyframe(&range, 10.0, 20.0).is_none());
    let range2 = FrameRangeVO::new(FrameNumber::new(5), FrameNumber::new(10));
    assert_eq!(
        build_lead_in_motion_keyframe(&range2, 10.0, 20.0)
            .expect("some")
            .frame,
        4
    );
    assert_eq!(
        build_lead_in_brush_keyframe(&range2, 10.0, 20.0, 10.0)
            .expect("some")
            .frame,
        4
    );
    assert_eq!(
        build_lead_in_drag_keyframe(&range2, 10.0, 20.0)
            .expect("some")
            .frame,
        4
    );
}

#[test]
fn unit_compute_reveal_frame_range_no_clip() {
    let (start, end, clamped) = compute_reveal_frame_range(10, 50, 0.0, 30.0);
    assert_eq!((start, end), (10, 50));
    assert!(!clamped);
}

#[test]
fn unit_compute_reveal_frame_range_with_clip() {
    let (start, end, clamped) = compute_reveal_frame_range(10, 50, 0.5, 30.0);
    assert_eq!(start, 10);
    assert_eq!(end, 35);
    assert!(!clamped);
}

#[test]
fn unit_compute_reveal_frame_range_clamps_to_keep_tail() {
    let (start, end, clamped) = compute_reveal_frame_range(10, 20, 1.0, 30.0);
    assert_eq!(start, 10);
    assert_eq!(end, 11);
    assert!(clamped);
}

#[test]
fn unit_clip_clamp_warning_latches_once() {
    reset_clip_clamp_warning();
    assert!(!clip_clamp_has_warned());
    warn_clip_clamped(10, 20, 1.0, 30.0);
    assert!(clip_clamp_has_warned());
    warn_clip_clamped(10, 20, 1.0, 30.0);
    // Second call is a no-op but state stays true.
    assert!(clip_clamp_has_warned());
    reset_clip_clamp_warning();
}

#[test]
fn unit_motion_quality_rejects_nonfinite() {
    let keyframes = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(1, f64::INFINITY, 0.0, 1.0),
    ];
    let issues = motion_quality_issues(&keyframes);
    assert!(!issues.is_empty());
}

#[test]
fn unit_motion_quality_accepts_smooth_curve() {
    // Decaying-velocity ease-in (settles): last speed is near zero, so no
    // terminal-velocity flag and no acceleration discontinuity.
    let settling: Vec<MotionKeyframeVO> = (0..=20)
        .map(|i| {
            let t = i as f64 / 20.0;
            let eased = 1.0 - (1.0 - t).powi(3);
            MotionKeyframeVO::new(i, eased * 200.0, 0.0, 1.0)
        })
        .collect();
    let issues = motion_quality_issues(&settling);
    assert!(issues.is_empty(), "unexpected: {issues:?}");
}

#[test]
fn unit_motion_quality_flags_constant_velocity_terminal() {
    // Uniform speed never settles: last == peak, so the terminal-velocity
    // branch fires.
    let keyframes: Vec<MotionKeyframeVO> = (0..=10)
        .map(|i| MotionKeyframeVO::new(i, i as f64 * 10.0, 0.0, 1.0))
        .collect();
    let issues = motion_quality_issues(&keyframes);
    assert!(
        issues
            .iter()
            .any(|issue| issue == "terminal velocity is too high for a clean settlement"),
        "{issues:?}"
    );
}

#[test]
fn unit_brush_keyframe_vo_construction() {
    let kf = BrushKeyframeVO::new(5, 0.5, 12.0, 1.0);
    assert_eq!(kf.frame, 5);
    assert_eq!(kf.pressure, 0.5);
}

#[test]
fn unit_drag_keyframe_vo_construction() {
    let kf = DragKeyframeVO::new(3, 100.0, 200.0);
    assert_eq!(kf.frame, 3);
    assert_eq!(kf.x, 100.0);
}
