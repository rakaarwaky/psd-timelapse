//! Unit tests for the camera projection capability (AES403: tests live in
//! `tests/`, not inline in the capability source).
//!
//! Covers the review regressions:
//! - BE-S3-001: brush-layer `BrushReveal_{id}` 3D whitelist emission
//! - BE-S3-002: negative layer bounds preserve the scene origin
//! - BE-S3-004: byte-identical builds across runs
//! - BE-S3-006: sparse sampling includes curve kinks
//! - BE-S3-007: synchronized brush and drag tracking

use std::collections::HashMap;

use psd_animator::CapabilitiesCameraProjection;
use psd_animator::contract_animator_protocol::ICameraProjectionProtocol;
use psd_animator::taxonomy_animator_vo::{
    AnimatorLayerManifestVO, DragKeyframeVO, FrameNumber, FrameRangeVO, MotionKeyframeVO,
    SourceDirectionVO,
};
use psd_scripting::{CanvasVO, LayerManifest, ScriptingManifest};
use psd_shared::taxonomy_common_vo::Rect2D;

fn manifest_layers(manifest: &ScriptingManifest) -> Vec<LayerManifest> {
    manifest.layers.clone()
}

fn test_layer(
    id: &str,
    animation_type: &str,
    bounds: Rect2D,
    visible_range: (u64, u64),
) -> LayerManifest {
    LayerManifest {
        id: id.to_owned(),
        name: id.to_string(),
        bounds,
        visible: true,
        sequence_folder: format!("{id}/"),
        animation_type: animation_type.parse().expect("valid animation type"),
        motion: String::new(),
        source_direction: "top".to_owned(),
        visible_range,
        duration: 0.2,
        clip_duration: 0.0,
        blend_mode: "normal".to_owned(),
        mask_texture_path: None,
    }
}

fn test_manifest(layers: Vec<LayerManifest>) -> ScriptingManifest {
    test_manifest_with_total(layers, 12)
}

/// Build a test manifest with an explicit total frame count.
fn test_manifest_with_total(layers: Vec<LayerManifest>, total_frames: u64) -> ScriptingManifest {
    ScriptingManifest {
        total_frames,
        duration_seconds: total_frames as f64 / 30.0,
        layers,
        ..Default::default()
    }
}

fn layer_vo(
    layer_id: &str,
    animation_type: &str,
    motion_keyframes: Vec<MotionKeyframeVO>,
) -> AnimatorLayerManifestVO {
    AnimatorLayerManifestVO {
        layer_id: layer_id.to_owned(),
        name: layer_id.to_owned(),
        animation_type: animation_type.parse().expect("valid animation type"),
        source_direction: SourceDirectionVO::new("top"),
        frame_range: FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(11)),
        bounds: Rect2D::default(),
        visible: true,
        motion_keyframes,
        brush_keyframes: Vec::new(),
        drag_keyframes: Vec::new(),
    }
}

/// BE-S3-001: brush layers with motion keyframes MUST emit the
/// `BrushReveal_{id}` whitelist entry; drag and none layers must not.
#[test]
fn brush_layer_emits_brush_reveal_whitelist_entry() {
    let layers = manifest_layers(&test_manifest(vec![
        test_layer("layer_0", "brush", Rect2D::default(), (0, 6)),
        test_layer("layer_1", "drag", Rect2D::default(), (0, 6)),
        test_layer("layer_2", "none", Rect2D::default(), (0, 6)),
    ]));
    let animator_layers: HashMap<String, AnimatorLayerManifestVO> = [
        (
            "layer_0".to_owned(),
            layer_vo(
                "layer_0",
                "brush",
                vec![MotionKeyframeVO::new(0, 10.0, 10.0, 1.0)],
            ),
        ),
        (
            "layer_1".to_owned(),
            layer_vo(
                "layer_1",
                "drag",
                vec![MotionKeyframeVO::new(0, 10.0, 10.0, 1.0)],
            ),
        ),
        (
            "layer_2".to_owned(),
            layer_vo("layer_2", "none", Vec::new()),
        ),
    ]
    .into_iter()
    .collect();
    let names = CapabilitiesCameraProjection::three_d_layer_names(&layers, &animator_layers);
    assert!(
        names.iter().any(|n| n == "BrushReveal_layer_0"),
        "brush layer with motion keyframes must be whitelisted: {names:?}"
    );
    assert!(
        !names.iter().any(|n| n == "BrushReveal_layer_1"),
        "drag layers carry no brush capsules: {names:?}"
    );
    assert!(
        !names.iter().any(|n| n == "BrushReveal_layer_2"),
        "none layers carry no brush capsules: {names:?}"
    );
    assert!(
        names.iter().any(|n| n == "layer_2"),
        "static layers are always whitelisted: {names:?}"
    );
}

/// BE-S3-002: negative layer origins must be preserved in the framing
/// config, not clamped to zero.
#[test]
fn negative_layer_bounds_preserve_scene_origin() {
    let manifest = test_manifest(vec![test_layer(
        "layer_0",
        "none",
        Rect2D {
            x: -100.0,
            y: -50.0,
            width: 200.0,
            height: 100.0,
        },
        (0, 6),
    )]);
    let build = CapabilitiesCameraProjection
        .compute_build(&manifest, &HashMap::new())
        .expect("build");
    assert_eq!(build.framing.scene_origin, (-100, -50));
}

/// BE-S3-004: repeated builds on identical input produce byte-identical
/// serialized payloads.
#[test]
fn build_is_deterministic_across_runs() {
    let manifest = test_manifest(vec![
        test_layer("layer_0", "none", Rect2D::default(), (0, 6)),
        test_layer("layer_1", "none", Rect2D::default(), (6, 12)),
    ]);
    let keyframes: HashMap<String, AnimatorLayerManifestVO> = [
        layer_vo("layer_0", "none", Vec::new()),
        layer_vo("layer_1", "none", Vec::new()),
    ]
    .into_iter()
    .map(|vo| (vo.layer_id.clone(), vo))
    .collect();
    let capability = CapabilitiesCameraProjection;
    let a = serde_json::to_string(
        &capability
            .compute_build(&manifest, &keyframes)
            .expect("build a"),
    )
    .expect("serialize a");
    let b = serde_json::to_string(
        &capability
            .compute_build(&manifest, &keyframes)
            .expect("build b"),
    )
    .expect("serialize b");
    assert_eq!(a, b, "two identical builds must serialize identically");
}

/// Sparse target frames must include the intro frame, each animated
/// layer's start/end frames, the final frame, and the curve-kink frames
/// (transition-window starts, intro hold boundary, outro lead) (BE-S3-006).
///
/// Note: `animation_type == "none"` layers are not tracked in the camera
/// timeline, so we use "brush" to register them as animated layers.
#[test]
fn sparse_target_frames_include_curve_kinks() {
    let mut manifest = test_manifest(vec![
        test_layer("layer_0", "brush", Rect2D::default(), (0, 60)),
        test_layer("layer_1", "brush", Rect2D::default(), (90, 120)),
    ]);
    manifest.total_frames = 120;
    let build = CapabilitiesCameraProjection
        .compute_build(&manifest, &HashMap::new())
        .expect("build");
    let frames: Vec<usize> = build
        .camera_transform_keyframes
        .iter()
        .map(|k| k.frame_index)
        .collect();
    assert!(frames.contains(&0), "intro frame expected: {frames:?}");
    assert!(frames.contains(&60), "layer 0 end expected: {frames:?}");
    assert!(frames.contains(&90), "layer 1 start expected: {frames:?}");
    assert!(frames.contains(&119), "final frame expected: {frames:?}");
    // Directed transition window: min(15+9, hold=30) = 24 →
    // start at 90 - 24 = 66 (distinct kink inside the 60..90 hold).
    assert!(
        frames.contains(&66),
        "transition window start expected: {frames:?}"
    );
    assert!(
        !frames.contains(&102),
        "outro must not begin before the final layer ends"
    );
}

/// Two-layer transition windows must be deterministic: the weighted
/// focus blend runs in a fixed order (BE-S3-004).
#[test]
fn two_layer_transition_is_deterministic() {
    let manifest = test_manifest(vec![
        test_layer(
            "layer_0",
            "none",
            Rect2D {
                x: 0.0,
                y: 0.0,
                width: 100.0,
                height: 100.0,
            },
            (0, 60),
        ),
        test_layer(
            "layer_1",
            "none",
            Rect2D {
                x: 400.0,
                y: 0.0,
                width: 100.0,
                height: 100.0,
            },
            (60, 120),
        ),
    ]);
    let capability = CapabilitiesCameraProjection;
    let empty: HashMap<String, AnimatorLayerManifestVO> = HashMap::new();
    let build_a = capability
        .compute_build(&manifest, &empty)
        .expect("build a");
    let build_b = capability
        .compute_build(&manifest, &empty)
        .expect("build b");
    assert_eq!(build_a, build_b, "identical inputs must build identically");
}

/// SA-S1-001: 3D whitelist dedup by display name; duplicate names collapse.
#[test]
fn three_d_layer_names_dedup_by_name() {
    let mut manifest = test_manifest(vec![
        test_layer("layer_a", "brush", Rect2D::default(), (0, 60)),
        test_layer("layer_a", "brush", Rect2D::default(), (60, 120)), // duplicate name
        test_layer("layer_b", "brush", Rect2D::default(), (120, 180)),
    ]);
    manifest.total_frames = 120;
    let capability = CapabilitiesCameraProjection;
    let build = capability
        .compute_build(&manifest, &HashMap::new())
        .expect("build");
    let names = build.three_d_layers;
    // Duplicate display name "layer_a" must collapse to one entry.
    assert_eq!(names.iter().filter(|n| *n == "layer_a").count(), 1);
    assert_eq!(names.iter().filter(|n| *n == "layer_b").count(), 1);
}

#[test]
fn camera_tracks_rendered_brush_and_drag_segments() {
    let bounds = Rect2D {
        x: 400.0,
        y: 200.0,
        width: 100.0,
        height: 100.0,
    };
    let mut manifest = test_manifest_with_total(
        vec![
            // Visible ranges are explicit hand-built inputs mirroring the 30 fps
            // pre-scale baseline shape: intro ends at frame 36, brush reveal spans
            // 36..126 (2.5 s + 0.5 s clip), hold to 156, drag spans 156..261
            // (3.0 s + 0.5 s clip). Since the manifest is constructed directly,
            // these ranges are independent of TIMELINE_SPEED_FACTOR.
            test_layer("brush", "brush", bounds, (36, 126)),
            test_layer("drag", "drag", bounds, (156, 261)),
        ],
        321,
    );
    manifest.canvas = Some(CanvasVO {
        width: 1500.0,
        height: 1500.0,
    });
    let brush = layer_vo(
        "brush",
        "brush",
        vec![
            MotionKeyframeVO::new(35, 450.0, 200.0, 1.0),
            MotionKeyframeVO::new(60, 525.0, 210.0, 1.0),
            MotionKeyframeVO::new(111, 450.0, 300.0, 1.0),
        ],
    );
    let mut drag = layer_vo("drag", "drag", Vec::new());
    drag.drag_keyframes = vec![
        DragKeyframeVO::new(155, -1300.0, -1500.0),
        DragKeyframeVO::new(246, 450.0, 250.0),
    ];
    let keyframes = HashMap::from([("brush".to_owned(), brush), ("drag".to_owned(), drag)]);
    let capability = CapabilitiesCameraProjection;
    let build = capability
        .compute_build(&manifest, &keyframes)
        .expect("build");
    let animator_json = keyframes.clone();
    let layers = manifest_layers(&manifest);

    // Exercise the serialized track's linear interpolation and the frame API.
    let keys = &build.camera_transform_keyframes;
    for (start, end, from, to) in [
        (36, 111, (450.0, 200.0), (450.0, 300.0)),
        (156, 246, (-1300.0, -1500.0), (450.0, 250.0)),
    ] {
        for frame in [
            start,
            (start + end) / 2,
            start + (end - start) * 4 / 5,
            (start + 9 * end) / 10,
            end,
        ] {
            let before = keys
                .iter()
                .rev()
                .find(|key| key.frame_index <= frame)
                .unwrap();
            let after = keys.iter().find(|key| key.frame_index >= frame).unwrap();
            let position =
                psd_animator::CameraTransformKeyframe::lerp_between(before, after, frame)
                    .camera_position;
            let sampled = capability
                .compute_frame_camera_transform(
                    &layers,
                    &HashMap::new(),
                    &animator_json,
                    frame,
                    &build.framing,
                    Some(&build.camera_timeline),
                )
                .expect("frame transform")
                .camera_position;
            let t = (frame - start) as f32 / (end - start) as f32;
            let (x, y) = if start == 156 && frame < 228 {
                // The previous brush hands off from (450, 300) at frame 132.
                // The drag and camera meet at (100, -100) at frame 228.
                let approach = (frame - 132) as f32 / (228.0 - 132.0);
                (450.0 - 350.0 * approach, 300.0 - 400.0 * approach)
            } else if start == 36 {
                if frame <= 60 {
                    let phase = (frame - 36) as f32 / 24.0;
                    (450.0 + 75.0 * phase, 200.0 + 10.0 * phase)
                } else {
                    let phase = (frame - 60) as f32 / 51.0;
                    (525.0 - 75.0 * phase, 210.0 + 90.0 * phase)
                }
            } else {
                (from.0 + (to.0 - from.0) * t, from.1 + (to.1 - from.1) * t)
            };
            let x = (x - 750.0) * 0.72;
            let y = (y - 750.0) * 0.72;
            for actual in [position, sampled] {
                assert!((actual.x - x).abs() < 0.001, "frame {frame}: {actual:?}");
                assert!((actual.y - y).abs() < 0.001, "frame {frame}: {actual:?}");
            }
        }
    }
    let position_at = |frame| {
        keys.iter()
            .find(|key| key.frame_index == frame)
            .unwrap()
            .camera_position
    };
    assert_eq!(
        position_at(111),
        position_at(126),
        "hold the brush endpoint"
    );
    assert_eq!(
        position_at(228).z,
        position_at(246).z,
        "start the outro after drag motion"
    );
}

#[test]
fn drag_camera_arrives_at_twenty_percent_with_layer_then_follows() {
    // These are PSD coordinates: y=100 -> 0 must meet the camera at 20,
    // then follow y=8 and finally y=0. Exercise both travel directions and
    // the exact sparse camera track sent to the compositor.
    for (from, to) in [(100.0_f32, 0.0_f32), (0.0, 100.0)] {
        let mut manifest = test_manifest_with_total(
            vec![test_layer(
                "drag",
                "drag",
                Rect2D {
                    x: 0.0,
                    y: 0.0,
                    width: 100.0,
                    height: 100.0,
                },
                (10, 110),
            )],
            200,
        );
        manifest.canvas = Some(CanvasVO {
            width: 1500.0,
            height: 1500.0,
        });
        let mut drag = layer_vo("drag", "drag", Vec::new());
        drag.drag_keyframes = vec![
            DragKeyframeVO::new(10, 50.0, from.into()),
            DragKeyframeVO::new(60, 50.0, f64::from(to + (from - to) * 0.4)),
            DragKeyframeVO::new(110, 50.0, to.into()),
        ];
        let entries = HashMap::from([("drag".to_owned(), drag)]);
        let cap = CapabilitiesCameraProjection;
        let build = cap.compute_build(&manifest, &entries).unwrap();
        let layers = manifest_layers(&manifest);
        let json = entries.clone();
        let keys = &build.camera_transform_keyframes;
        assert!(
            keys.iter().any(|k| k.frame_index == 85),
            "the meeting frame must be exported"
        );
        let meeting = to + (from - to) * 0.2;
        // The intro begins its approach at frame 2 from the canvas center.
        let approach = |frame: f32| 750.0 + (meeting - 750.0) * (frame - 2.0) / 83.0;
        for (frame, expected) in [
            (10, approach(10.0)),
            (40, approach(40.0)),
            (84, approach(84.0)),
            (85, meeting),
            (86, to + (from - to) * 0.192),
            (100, to + (from - to) * 0.08),
            (110, to),
        ] {
            let before = keys.iter().rev().find(|k| k.frame_index <= frame).unwrap();
            let after = keys.iter().find(|k| k.frame_index >= frame).unwrap();
            let emitted = psd_animator::CameraTransformKeyframe::lerp_between(before, after, frame)
                .camera_position;
            let sampled = cap
                .compute_frame_camera_transform(
                    &layers,
                    &HashMap::new(),
                    &json,
                    frame,
                    &build.framing,
                    Some(&build.camera_timeline),
                )
                .unwrap()
                .camera_position;
            let expected_y = (expected - 750.0) * 0.72;
            for actual in [emitted, sampled] {
                assert!(
                    (actual.y - expected_y).abs() < 0.001,
                    "frame {frame}, expected {expected_y}, actual {actual:?}"
                );
            }
        }
    }
}

#[test]
fn camera_holds_final_target_until_configured_outro() {
    let mut manifest = test_manifest_with_total(
        vec![test_layer(
            "design",
            "brush",
            Rect2D {
                x: 100.0,
                y: 200.0,
                width: 300.0,
                height: 100.0,
            },
            (36, 150),
        )],
        270,
    );
    manifest.fps = 30.0;
    let layer = layer_vo(
        "design",
        "brush",
        vec![
            MotionKeyframeVO::new(36, 100.0, 250.0, 1.0),
            MotionKeyframeVO::new(135, 400.0, 250.0, 1.0),
        ],
    );
    let build = CapabilitiesCameraProjection
        .compute_build(&manifest, &HashMap::from([("design".to_owned(), layer)]))
        .unwrap();
    let at = |frame| {
        build
            .camera_transform_keyframes
            .iter()
            .find(|key| key.frame_index == frame)
            .unwrap()
            .camera_position
    };
    // total_frames = 270 at 30 fps (9.0 s); the outro starts OUTRO_DURATION before
    // the last frame: 270 - round(OUTRO_DURATION * 30) = 240; final frame = 269.
    let outro_frames = (psd_scripting::OUTRO_DURATION * manifest.fps).round_ties_even() as usize;
    let expected_outro_start = manifest.total_frames as usize - outro_frames;
    let final_frame = manifest.total_frames as usize - 1;
    assert_eq!(
        build.camera_timeline.camera_outro.start_frame,
        expected_outro_start
    );
    assert_eq!(at(135), at(150));
    assert_eq!(at(150), at(expected_outro_start));
    assert_ne!(at(expected_outro_start), at(final_frame));
}

#[test]
fn fractional_frame_rate_preserves_scripted_hold_through_manifest_roundtrip() {
    use psd_scripting::{
        CapabilitiesManifestWriter, CapabilitiesTimelineCalculator, IManifestWriterProtocol,
        ITimelineCalculatorProtocol, LayerClassificationVO, LayerVO, ManifestContextVO,
        RevealStyleVO, TimelineConfigVO,
    };
    use psd_shared::taxonomy_common_vo::FrameRate;

    let fps = 29.97;
    let layers = vec![LayerVO::new("design", "design")];
    let classes = vec![LayerClassificationVO {
        reveal_style: RevealStyleVO::Brush,
        ..Default::default()
    }];
    // Pre-outro offset: intro beat + zoom glide + brush reveal + clip-mask hold.
    let pre_outro_offset = psd_scripting::INTRO_DURATION
        + psd_scripting::INTRO_ZOOM_DURATION
        + psd_scripting::BRUSH_DURATION
        + psd_scripting::CLIP_MASK_DURATION_SECONDS;
    // The first case also straddles a frame boundary if seconds are rounded
    // to milliseconds before the animator reads them.
    // total_frames = round(pre_outro_frame + OUTRO_DURATION * fps): 180.47 -> 180, 180.51 -> 181.
    for pre_outro_frame in [150.5005, 150.54] {
        let expected_total_frames =
            (pre_outro_frame + psd_scripting::OUTRO_DURATION * fps).round_ties_even() as u64;
        let expected_outro_start = pre_outro_frame.round_ties_even() as usize;
        let hold = pre_outro_frame / fps - pre_outro_offset;
        let timeline = CapabilitiesTimelineCalculator::new()
            .build_timeline(
                &layers,
                &classes,
                Some(TimelineConfigVO {
                    fps,
                    hold_after_reveal: hold,
                }),
            )
            .unwrap();
        let manifest = CapabilitiesManifestWriter::new()
            .generate_manifest(
                &timeline,
                &ManifestContextVO::from_layers(&layers),
                Some(FrameRate::new(fps)),
                None,
            )
            .unwrap();
        let manifest = ScriptingManifest::from_json(&manifest.to_json().unwrap()).unwrap();
        assert_eq!(manifest.duration_seconds, timeline.duration());
        assert_eq!(manifest.total_frames, expected_total_frames);
        let layer = layer_vo(
            "design",
            "brush",
            vec![
                MotionKeyframeVO::new(36, 100.0, 250.0, 1.0),
                MotionKeyframeVO::new(110, 400.0, 250.0, 1.0),
            ],
        );
        let animator = HashMap::from([("design".to_owned(), layer)]);
        let cap = CapabilitiesCameraProjection;
        let build = cap.compute_build(&manifest, &animator).unwrap();
        assert_eq!(
            build.camera_timeline.camera_outro.start_frame,
            expected_outro_start
        );
        let json = animator.clone();
        let manifest_layers = manifest_layers(&manifest);
        let sample = |frame| {
            cap.compute_frame_camera_transform(
                &manifest_layers,
                &HashMap::new(),
                &json,
                frame,
                &build.framing,
                Some(&build.camera_timeline),
            )
            .unwrap()
            .camera_position
        };
        assert_eq!(sample(150), sample(151));
        assert_ne!(sample(151), sample(160));
    }
}

#[test]
fn outro_settles_on_rendered_frame_and_frame_api_accepts_missing_context() {
    // 9.0 s is an explicit test duration (independent of TIMELINE_SPEED_FACTOR),
    // chosen large enough that the camera outro fits at every tested fps.
    let duration_seconds = 9.0;
    for fps in [24.0, 30.0, 60.0] {
        let mut manifest = test_manifest_with_total(
            vec![test_layer(
                "design",
                "brush",
                Rect2D {
                    x: 100.0,
                    y: 200.0,
                    width: 300.0,
                    height: 100.0,
                },
                (36, 150),
            )],
            (fps * duration_seconds) as u64,
        );
        manifest.fps = fps;
        manifest.duration_seconds = duration_seconds;
        let layer = layer_vo(
            "design",
            "brush",
            vec![
                MotionKeyframeVO::new(36, 100.0, 250.0, 1.0),
                MotionKeyframeVO::new(135, 400.0, 250.0, 1.0),
            ],
        );
        let animator = HashMap::from([("design".to_owned(), layer)]);
        let cap = CapabilitiesCameraProjection;
        let build = cap.compute_build(&manifest, &animator).unwrap();
        let layers = manifest_layers(&manifest);
        let json = animator.clone();
        let start = build.camera_timeline.camera_outro.start_frame;
        let end = manifest.total_frames as usize - 1;
        let sample = |frame| {
            cap.compute_frame_camera_transform(
                &layers,
                &HashMap::new(),
                &json,
                frame,
                &build.framing,
                Some(&build.camera_timeline),
            )
            .unwrap()
        };
        assert_eq!(sample(150).camera_position, sample(start).camera_position);
        assert_eq!(sample(0).camera_position.z, 1650.0);
        assert_eq!(sample(end).camera_position.z, sample(0).camera_position.z);
        assert!(sample(start).camera_position.z < sample(0).camera_position.z);
        assert_eq!(sample(end).camera_position.x, 0.0);
        assert_eq!(sample(end).camera_position.y, 0.0);
        assert!((sample(end).camera_zoom - 1.0).abs() < 1e-5);
        assert_eq!(
            build.camera_transform_keyframes.last().unwrap(),
            &sample(end)
        );
        let fallback = |frame| {
            cap.compute_frame_camera_transform(
                &layers,
                &HashMap::new(),
                &json,
                frame,
                &build.framing,
                None,
            )
            .expect("omitted timeline remains supported")
        };
        assert_eq!(fallback(135), sample(135));
        assert_eq!(fallback(150).camera_position, sample(150).camera_position);
        assert_eq!(fallback(151).frame_index, 151);
        assert_ne!(fallback(151).camera_position, fallback(150).camera_position);
        // Frame 204 probes the no-timeline fallback past the last motion keyframe
        // (135), where the camera settles back on the scene centre (x=0, y=0).
        assert_eq!(fallback(204).camera_position.x, 0.0);
        assert_eq!(fallback(204).camera_position.y, 0.0);
    }
}
