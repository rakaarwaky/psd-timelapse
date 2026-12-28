//! Unit test: `build_brush_manifest` only includes layers whose
//! `animation_type` is `"brush"` (drag layers are excluded).

use std::collections::HashMap;

use psd_animator::{
    AnimatorLayerManifestVO, BrushPathAnimator, FrameNumber, FrameRangeVO, IAnimateBrushProtocol,
    MotionKeyframeVO, SourceDirectionVO,
};
use psd_shared::taxonomy_common_vo::{AnimationTypeVO, Rect2D};

fn layer(
    id: &str,
    name: &str,
    animation_type: &str,
    keyframes: Vec<MotionKeyframeVO>,
) -> AnimatorLayerManifestVO {
    let mut layer = AnimatorLayerManifestVO::new(
        id.to_owned(),
        name.to_owned(),
        animation_type.parse().expect("valid animation type"),
        SourceDirectionVO::new("center"),
        FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(10)),
        Rect2D {
            x: 0.0,
            y: 0.0,
            width: 100.0,
            height: 100.0,
        },
    );
    layer.motion_keyframes = keyframes;
    layer
}

fn motion_keyframes() -> Vec<MotionKeyframeVO> {
    vec![
        MotionKeyframeVO::new(0, 1.0, 2.0, 1.0),
        MotionKeyframeVO::new(10, 3.0, 4.0, 1.0),
    ]
}

#[test]
fn build_brush_manifest_filters_by_animation_type() {
    let brush_layer = layer("l1", "Brush Layer", "brush", motion_keyframes());
    let drag_layer = layer("l2", "Drag Layer", "drag", motion_keyframes());
    let mut map = HashMap::new();
    map.insert("l1".to_owned(), brush_layer);
    map.insert("l2".to_owned(), drag_layer);

    let build = BrushPathAnimator
        .build_brush_manifest(&map)
        .expect("brush manifest build must exist");
    // Only the brush layer must appear; the drag layer is excluded.
    assert_eq!(build.entries.len(), 1);
    assert_eq!(build.entries[0].name, "Brush Layer");
    assert_eq!(build.entries[0].animation_type, AnimationTypeVO::Brush);
}
