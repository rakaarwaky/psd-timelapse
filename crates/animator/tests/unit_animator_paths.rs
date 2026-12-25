//! Unit tests for pure animator math and VOs (AES704).

use psd_animator::contract_animator_protocol::{IAnimateBrushProtocol, IDragPathGeneratorProtocol};
use psd_animator::taxonomy_animator_vo::FrameNumber;
use psd_animator::taxonomy_animator_vo::{BrushKeyframeVO, DragKeyframeVO, MotionKeyframeVO};
use psd_animator::utility_animator_lead_in::{
    build_lead_in_brush_keyframe, build_lead_in_drag_keyframe, build_lead_in_motion_keyframe,
};
use psd_animator::{
    AnimatorDomainError, BrushPathAnimator, DragPathAnimator, FrameRangeVO, SourceDirectionVO,
};
use psd_animator::{
    clip_clamp_has_warned, compute_reveal_frame_range, motion_quality_issues, natural_arc,
    reset_clip_clamp_warning, silk_ease, warn_clip_clamped,
};
use psd_shared::taxonomy_common_vo::Rect2D;

#[test]
fn unit_calculate_timeline_rejects_invalid_source_direction() {
    use psd_animator::capabilities_animator_runner::AnimatorCapability;
    use psd_animator::contract_animator_protocol::IAnimatorProtocol;
    use psd_scripting::taxonomy_scripting_vo::{LayerManifest, ScriptingManifest};

    let layer = LayerManifest {
        id: "layer_1".into(),
        name: "Test Layer".into(),
        bounds: psd_shared::taxonomy_common_vo::Rect2D {
            x: 0.0,
            y: 0.0,
            width: 100.0,
            height: 100.0,
        },
        animation_type: "drag".into(),
        source_direction: "diagonal".into(),
        visible_range: (0, 10),
        duration: 1.0,
        visible: true,
        sequence_folder: "layer_1/".into(),
        motion: "".into(),
        clip_duration: 0.0,
        blend_mode: "normal".into(),
        mask_texture_path: None,
    };

    let manifest = ScriptingManifest {
        total_frames: 60,
        fps: 30.0,
        duration_seconds: 2.0,
        layers: vec![layer],
        ..Default::default()
    };

    let capability = AnimatorCapability::new(
        std::sync::Arc::new(psd_animator::capabilities_manifest_writer::ManifestWriter::new()),
        std::sync::Arc::new(psd_animator::capabilities_drag_path::DragPathAnimator::new()),
        std::sync::Arc::new(psd_animator::capabilities_brush_path::BrushPathAnimator::new()),
    );
    let result = capability.calculate_timeline(&manifest, None);
    match result {
        Err(psd_animator::AnimatorDomainError::TrajectoryGeneration(_)) => {}
        other => panic!("expected TrajectoryGenerationError, got {other:?}"),
    }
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
fn unit_silk_ease_at_quarter_near_pysilk_value() {
    let v = silk_ease(0.25);
    assert!((v - 0.228769620292).abs() < 0.02, "got {v}");
}

#[test]
fn unit_world_anchor_identity_camera_maps_output_center_to_origin() {
    // The canonical camera looks at the origin head-on, so the output-center
    // pixel must map to the world origin on the z=0 plane.
    let camera = psd_animator::CameraState::canonical();
    let anchor =
        psd_animator::world_anchor_for_output_point((1080, 1920), (540.0, 960.0), &camera, 0.0);
    assert!(anchor.x.abs() < 1e-3, "x: {anchor:?}");
    assert!(anchor.y.abs() < 1e-3, "y: {anchor:?}");
    assert_eq!(anchor.z, 0.0);
}

#[test]
fn unit_world_anchor_non_identity_camera_with_center_output() {
    // A non-identity camera (position != target) still yields an anchor
    // on the plane (z == plane_z) near the world origin.
    let mut camera = psd_animator::CameraState::canonical();
    camera.position = psd_shared::Vector3::new(0.0, 10.0, 10.0);
    camera.target = psd_shared::Vector3::new(0.0, 0.0, 0.0);
    let anchor =
        psd_animator::world_anchor_for_output_point((1080, 1920), (540.0, 960.0), &camera, 0.0);
    assert_eq!(anchor.z, 0.0, "non-identity camera anchor z-plane");
    assert!(anchor.x.abs() < 1.0, "x: {anchor:?}");
    assert!(anchor.y.abs() < 1.0, "y: {anchor:?}");
}

#[test]
fn unit_world_anchor_identity_camera_with_degenerate_ray_output_center() {
    // Camera with position == target produces a degenerate forward vector.
    // The function must fall back to the position + plane_z instead of
    // dividing by zero.
    let camera = psd_animator::CameraState {
        position: psd_shared::Vector3::new(0.0, 0.0, 10.0),
        target: psd_shared::Vector3::new(0.0, 0.0, 10.0),
        ..Default::default()
    };
    let anchor =
        psd_animator::world_anchor_for_output_point((1080, 1920), (540.0, 960.0), &camera, 0.0);
    assert_eq!(anchor.z, 0.0, "degenerate ray anchor z-plane");
    // x, y should fall back to position.x/position.y
    assert_eq!(anchor.x, 0.0, "degenerate ray anchor x=position.x");
    assert_eq!(anchor.y, 0.0, "degenerate ray anchor y=position.y");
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

/// Extracts the `BrushPathError` display text from a failed `generate_brush_path` call.
fn expect_brush_path_error(
    result: Result<(Vec<MotionKeyframeVO>, Vec<BrushKeyframeVO>), AnimatorDomainError>,
) -> String {
    match result.expect_err("generate_brush_path must fail") {
        AnimatorDomainError::BrushPath(inner) => inner.to_string(),
        other => panic!("expected BrushPath error, got {other}"),
    }
}

#[test]
fn unit_brush_path_rejects_nan_bounds() {
    let animator = BrushPathAnimator::new();
    let range = FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(10));
    let message = expect_brush_path_error(animator.generate_brush_path(
        Rect2D {
            x: f64::NAN,
            y: 0.0,
            width: 100.0,
            height: 100.0,
        },
        range,
    ));
    assert!(
        message.contains("Unresolvable brush path: non-finite bound values"),
        "{message}"
    );
}

#[test]
fn unit_brush_path_rejects_positive_infinity_bounds() {
    let animator = BrushPathAnimator::new();
    let range = FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(10));
    let message = expect_brush_path_error(animator.generate_brush_path(
        Rect2D {
            x: f64::INFINITY,
            y: 0.0,
            width: 100.0,
            height: 100.0,
        },
        range,
    ));
    assert!(
        message.contains("Unresolvable brush path: non-finite bound values"),
        "{message}"
    );
}

#[test]
fn unit_brush_path_rejects_negative_infinity_bounds() {
    let animator = BrushPathAnimator::new();
    let range = FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(10));
    let message = expect_brush_path_error(animator.generate_brush_path(
        Rect2D {
            x: 0.0,
            y: f64::NEG_INFINITY,
            width: 100.0,
            height: 100.0,
        },
        range,
    ));
    assert!(
        message.contains("Unresolvable brush path: non-finite bound values"),
        "{message}"
    );
}

#[test]
fn unit_brush_path_rejects_zero_width_bounds() {
    let animator = BrushPathAnimator::new();
    let range = FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(10));
    let message = expect_brush_path_error(animator.generate_brush_path(
        Rect2D {
            x: 0.0,
            y: 0.0,
            width: 0.0,
            height: 100.0,
        },
        range,
    ));
    assert!(
        message.contains("Unresolvable brush path: zero-dimension bounds"),
        "{message}"
    );
}

#[test]
fn unit_brush_path_rejects_zero_height_bounds() {
    let animator = BrushPathAnimator::new();
    let range = FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(10));
    let message = expect_brush_path_error(animator.generate_brush_path(
        Rect2D {
            x: 0.0,
            y: 0.0,
            width: 100.0,
            height: 0.0,
        },
        range,
    ));
    assert!(
        message.contains("Unresolvable brush path: zero-dimension bounds"),
        "{message}"
    );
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
    let keyframes: Vec<MotionKeyframeVO> = (0..=10)
        .map(|i| {
            let t = i as f64 / 10.0;
            MotionKeyframeVO::new(i, t * 100.0, 0.0, 1.0)
        })
        .collect();
    // Uniform speed: terminal velocity equals peak → should flag terminal?
    // At constant velocity last == peak, 1.0 > 0.35 → terminal issue expected.
    // Use decaying velocity: quadratic ease-in that settles.
    let settling: Vec<MotionKeyframeVO> = (0..=20)
        .map(|i| {
            let t = i as f64 / 20.0;
            let eased = 1.0 - (1.0 - t).powi(3);
            MotionKeyframeVO::new(i, eased * 200.0, 0.0, 1.0)
        })
        .collect();
    let _ = keyframes;
    let issues = motion_quality_issues(&settling);
    assert!(issues.is_empty(), "unexpected: {issues:?}");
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

#[test]
fn unit_parse_source_direction_accepts_nine_labels() {
    for label in [
        "top",
        "bottom",
        "left",
        "right",
        "center",
        "top-left",
        "top-right",
        "bottom-left",
        "bottom-right",
    ] {
        let variant =
            psd_animator::taxonomy_animator_vo::parse_source_direction(label).expect("valid label");
        assert_eq!(variant.to_kebab_str(), label, "label roundtrip {label}");
    }
}

#[test]
fn unit_parse_source_direction_rejects_unknown_label() {
    let result = psd_animator::taxonomy_animator_vo::parse_source_direction("diagonal");
    assert!(result.is_err(), "diagonal must be rejected");
}

#[test]
fn unit_source_direction_vo_validated_normalizes_and_rejects() {
    let vo = psd_animator::SourceDirectionVO::validated("  Top  ").expect("valid input");
    assert_eq!(vo.value, "top");
    let err = psd_animator::SourceDirectionVO::validated("diagonal").unwrap_err();
    assert!(err.contains("Invalid source direction"), "err: {err}");
}
