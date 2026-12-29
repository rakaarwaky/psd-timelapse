#[test]
fn probe_brush_keyframes_debug() {
    use psd_compositor::capabilities_compositor_effectcraft_brush_apply::plan_brush_keyframes;
    use psd_compositor::taxonomy_compositor_vo::{
        BrushKeyframeVO, BrushLayerManifest, MotionKeyframeVO,
    };

    let layers = vec![BrushLayerManifest {
        brush_stroke: None,
        layer_id: "layer_1".to_string(),
        motion_keyframes: vec![MotionKeyframeVO::new(10, 10.0, 20.0, 0.25)],
        brush_keyframes: vec![BrushKeyframeVO::new(10, 1.0, 50.0, 0.6)],
    }];
    let ops = plan_brush_keyframes(
        &layers,
        30.0,
        (0.5, 10.0, 20.0),
        &std::collections::HashMap::new(),
    );
    for op in &ops {
        match op {
            psd_compositor::taxonomy_compositor_vo::BrushKeyframeOp::Scalar {
                path,
                time_sec,
                value,
            } => println!("SCALAR {} t={:.4} v={}", path, time_sec, value),
            psd_compositor::taxonomy_compositor_vo::BrushKeyframeOp::Vec3 {
                path,
                time_sec,
                value,
            } => println!("VECT   {} t={:.4} v={:?}", path, time_sec, value),
        }
    }
    drop(ops);
}
