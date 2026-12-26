//! Unit tests for the camera projection capability (AES403: tests live in
//! `tests/`, not inline in the capability source).
//!
//! Covers the review regressions:
//! - BE-S3-001: brush-layer `BrushReveal_{id}` 3D whitelist emission
//! - BE-S3-002: negative layer bounds preserve the scene origin
//! - BE-S3-004: byte-identical builds across runs
//! - BE-S3-006: sparse sampling includes curve kinks
//! - BE-S3-007: floor/hold motion keyframe selection

use std::collections::HashMap;

use psd_animator::CapabilitiesCameraProjection;
use psd_animator::contract_animator_protocol::ICameraProjectionProtocol;
use psd_animator::taxonomy_animator_vo::{
    AnimatorLayerManifestVO, FrameNumber, FrameRangeVO, MotionKeyframeVO, SourceDirectionVO,
};
use psd_scripting::{LayerManifest, ScriptingManifest};
use psd_shared::taxonomy_common_vo::Rect2D;
use serde_json::{Value, json};

/// Reproduce the capability's private layer→JSON shape used by the camera
/// math (reads `animation_type`, `visible_range`, `bounds`,
/// `source_direction`, `name`).
fn manifest_to_json_layers(manifest: &ScriptingManifest) -> Vec<Value> {
    manifest
        .layers
        .iter()
        .map(|layer| {
            serde_json::json!({
                "id": layer.id,
                "name": layer.name,
                "animation_type": layer.animation_type,
                "source_direction": layer.source_direction,
                "visible_range": [layer.visible_range.0, layer.visible_range.1],
                "bounds": {
                    "x": layer.bounds.x,
                    "y": layer.bounds.y,
                    "width": layer.bounds.width,
                    "height": layer.bounds.height
                }
            })
        })
        .collect()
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
        animation_type: animation_type.to_owned(),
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
        animation_type: animation_type.to_owned(),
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
    let layers = manifest_to_json_layers(&test_manifest(vec![
        test_layer("layer_0", "brush", Rect2D::default(), (0, 6)),
        test_layer("layer_1", "drag", Rect2D::default(), (0, 6)),
        test_layer("layer_2", "none", Rect2D::default(), (0, 6)),
    ]));
    let animator_layers: HashMap<String, Value> = [
        (
            "layer_0".to_owned(),
            serde_json::to_value(layer_vo(
                "layer_0",
                "brush",
                vec![MotionKeyframeVO::new(0, 10.0, 10.0, 1.0)],
            ))
            .expect("serialize"),
        ),
        // Drag layers carry no motion keyframes in the runner's
        // AnimatorLayerManifestVO for camera purposes: their tracking
        // comes from the manifest geometry + source direction, so no
        // capsule is whitelisted for them.
        (
            "layer_1".to_owned(),
            json!({
                "layer_id": "layer_1",
                "name": "layer_1",
                "animation_type": "drag",
                "motion_keyframes": []
            }),
        ),
        (
            "layer_2".to_owned(),
            serde_json::to_value(layer_vo("layer_2", "none", Vec::new())).expect("serialize"),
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
    // Directed transition window: min(15+9, max(12, hold=30)) = 24 →
    // start at 90 - 24 = 66 (distinct kink inside the 60..90 hold).
    assert!(
        frames.contains(&66),
        "transition window start expected: {frames:?}"
    );
    // Outro lead of the final layer end (120 - 18 = 102).
    assert!(frames.contains(&102), "outro lead expected: {frames:?}");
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

/// BE-S3-007: manifest_motion_keyframe applies floor-hold selection — the
/// last keyframe at or before `frame_index` — and is resolved through the
/// per-frame transform path. Keyframes are resolved at
/// `tracking_frame = frame_index - CAMERA_FOLLOW_THROUGH_FRAMES`, so
/// floor-hold boundaries shift by the follow-through lag.
#[test]
fn brush_keyframe_floor_hold_selection() {
    // Brush layer with keyframes at frames 0 (x=0) and 10 (x=500).
    //   frame_index 12 -> tracking_frame 9  -> picks kf at frame 0 (x=0)
    //   frame_index 13 -> tracking_frame 10 -> picks kf at frame 10 (x=500)
    // Floor-hold camera targets must therefore differ between frames 12
    // and 13.
    let mut manifest = test_manifest(vec![test_layer(
        "l0",
        "brush",
        Rect2D {
            x: 0.0,
            y: 0.0,
            width: 100.0,
            height: 100.0,
        },
        (0, 60),
    )]);
    manifest.total_frames = 60;
    let capability = CapabilitiesCameraProjection;
    let build = capability
        .compute_build(&manifest, &HashMap::new())
        .expect("build");
    let framing = build.framing;
    let layers = manifest_to_json_layers(&manifest);

    let mut animator_layers: HashMap<String, Value> = HashMap::new();
    animator_layers.insert(
        "l0".to_owned(),
        serde_json::to_value(AnimatorLayerManifestVO {
            layer_id: "l0".to_owned(),
            name: "l0".to_owned(),
            animation_type: "brush".to_owned(),
            source_direction: SourceDirectionVO::new("top"),
            frame_range: FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(11)),
            bounds: Rect2D::default(),
            visible: true,
            motion_keyframes: vec![
                MotionKeyframeVO::new(0, 0.0, 0.0, 0.0),
                MotionKeyframeVO::new(10, 500.0, 0.0, 0.0),
            ],
            brush_keyframes: Vec::new(),
            drag_keyframes: Vec::new(),
        })
        .expect("serialize"),
    );

    let pos_12 = capability
        .compute_frame_camera_transform(
            &layers,
            &HashMap::new(),
            &animator_layers,
            12,
            &framing,
            None,
        )
        .expect("frame 12 transform")
        .camera_position;
    let pos_13 = capability
        .compute_frame_camera_transform(
            &layers,
            &HashMap::new(),
            &animator_layers,
            13,
            &framing,
            None,
        )
        .expect("frame 13 transform")
        .camera_position;
    assert_ne!(
        pos_12, pos_13,
        "floor-hold must switch keyframes between tracking frames 9 and 10"
    );
}
