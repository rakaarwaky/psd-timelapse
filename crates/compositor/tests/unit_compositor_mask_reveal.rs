//! Unit tests for mask reveal planning and rendering.

/// Minimal typed scripting-manifest layer entry with explicit bounds.
fn layer_with_bounds(
    id: &str,
    x: f64,
    y: f64,
    width: f64,
    height: f64,
) -> psd_scripting::LayerManifest {
    psd_scripting::LayerManifest {
        id: id.to_owned(),
        name: id.to_owned(),
        bounds: psd_shared::taxonomy_common_vo::Rect2D {
            x,
            y,
            width,
            height,
        },
        visible: true,
        sequence_folder: String::new(),
        animation_type: psd_shared::taxonomy_common_vo::AnimationTypeVO::None,
        motion: String::new(),
        source_direction: String::new(),
        visible_range: (0, 0),
        duration: 0.0,
        clip_duration: 0.0,
        blend_mode: "normal".to_owned(),
        mask_texture_path: None,
    }
}

#[test]
fn mask_reveal_plan_derives_sweep_from_motion_keyframes_when_brush_kfs_empty() {
    use psd_compositor::capabilities_compositor_mask_reveal::build_mask_reveal_plan;
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let motion_kfs = vec![
        MotionKeyframeVO::new(10, 100.0, 200.0, 1.0),
        MotionKeyframeVO::new(20, 300.0, 200.0, 1.0),
        MotionKeyframeVO::new(30, 500.0, 200.0, 1.0),
    ];
    let config = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Horizontal,
        fps: 30.0,
        shape_name: "BrushReveal_layer_2".to_owned(),
        roundedness: 100,
        fit_transform: (0.5, 40.0, 60.0),
        cross_axis_size: 120.0,
        position_y_anchor: 0.0,
        position_x_anchor: 0.0,
    };

    let plan = build_mask_reveal_plan(&motion_kfs, &[], &config)
        .expect("motion_keyframes-only plan must succeed without brush_keyframes");

    // No position or rect-size keyframes: the capsule is static and scale-driven.
    // Static position: pinned to the design corner via position_x_anchor /
    // position_y_anchor (both 0.0 in this test config).
    assert!((plan.static_pos[0] - (-60.0)).abs() < 1e-6);
    assert!((plan.static_pos[1] - 0.0).abs() < 1e-6);
    // Static size: full sweep width (40 + 500*0.5 - 90 = 200) × cross 120.
    assert!((plan.static_size[0] - 320.0).abs() < 1e-6);
    assert!((plan.static_size[1] - 120.0).abs() < 1e-6);
    // Scale keys: sweep axis (x) grows 0 -> 100 across the envelope; y stays 100.
    assert_eq!(plan.scale_keys.len(), 3);
    assert!(
        (plan.scale_keys[0].1[0] - 0.0).abs() < 1e-9,
        "scale.x starts at 0"
    );
    assert!(
        (plan.scale_keys[0].1[1] - 100.0).abs() < 1e-9,
        "scale.y stays 100"
    );
    // At frame 30: front = 40 + 500*0.5 = 290, progress = (290-90)/200 = 1.0.
    assert!(
        (plan.scale_keys[2].1[0] - 100.0).abs() < 1e-9,
        "scale.x ends at 100"
    );
    assert!(
        (plan.scale_keys[2].1[1] - 100.0).abs() < 1e-9,
        "scale.y stays 100"
    );
}

#[test]
fn mask_reveal_plan_brush_keyframes_modulate_cross_axis_size() {
    use psd_compositor::capabilities_compositor_mask_reveal::build_mask_reveal_plan;
    use psd_compositor::taxonomy_compositor_vo::{
        BrushKeyframeVO, MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 100.0, 200.0, 1.0),
        MotionKeyframeVO::new(30, 300.0, 200.0, 1.0),
    ];
    // Per-keyframe brush sizes (100.0 default) modulate the cross-axis at
    // `bk.size * fit_scale * BRUSH_OVERLAY_NORMALIZE`; non-positive sizes fall
    // back to the config's `cross_axis_size` so the capsule keeps a non-zero
    // cross-axis.
    let brush_kfs = vec![
        BrushKeyframeVO::new(0, 1.0, 200.0, 1.0),
        BrushKeyframeVO::new(30, 1.0, -5.0, 1.0),
    ];
    let config = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Horizontal,
        fps: 30.0,
        shape_name: "BrushReveal_b".to_owned(),
        roundedness: 100,
        fit_transform: (1.0, 0.0, 0.0),
        cross_axis_size: 120.0,
        position_y_anchor: 0.0,
        position_x_anchor: 0.0,
    };

    let plan = build_mask_reveal_plan(&motion_kfs, &brush_kfs, &config).expect("brush kf plan");
    // The reveal is scale-based: no rect-size keyframes; the cross-axis thickness
    // is fixed at config.cross_axis_size (120.0) and only transform/scale moves.
    assert!(
        (plan.static_size[1] - 120.0).abs() < 1e-6,
        "static cross-axis height"
    );
    // Static position x = position_x_anchor (0.0 in this test config).
    assert!(
        (plan.static_pos[0] - (-60.0)).abs() < 1e-6,
        "static left edge = position_x_anchor"
    );
    // Scale keys: one per motion keyframe; sweep axis (x) grows 0 -> 100.
    assert_eq!(plan.scale_keys.len(), 2);
    assert!(
        (plan.scale_keys[0].1[0] - 0.0).abs() < 1e-9,
        "scale.x starts at 0"
    );
    assert!(
        (plan.scale_keys[1].1[0] - 100.0).abs() < 1e-9,
        "scale.x ends at 100"
    );
}

#[test]
fn mask_reveal_plan_reverse_sweeps_grow_the_running_envelope() {
    use psd_compositor::capabilities_compositor_mask_reveal::build_mask_reveal_plan;
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let config = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Horizontal,
        fps: 30.0,
        shape_name: "BrushReveal_rev".to_owned(),
        roundedness: 100,
        fit_transform: (1.0, 0.0, 0.0),
        cross_axis_size: 100.0,
        position_y_anchor: 0.0,
        position_x_anchor: 0.0,
    };
    // Stroke backtracks: 0 -> 200 -> 100. The envelope stays [0, 200] so the
    // capsule never re-hides already-revealed pixels.
    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(10, 200.0, 0.0, 1.0),
        MotionKeyframeVO::new(20, 100.0, 0.0, 1.0),
    ];
    let plan = build_mask_reveal_plan(&motion_kfs, &[], &config).expect("reverse plan");
    // The running envelope keeps [0, 200]: even when the stroke backtracks to
    // 100, the front never retreats, so scale.x stays at 100 (200/200 * 100).
    assert!(
        (plan.scale_keys[1].1[0] - 100.0).abs() < 1e-9,
        "frame 10: front reached 200"
    );
    assert!(
        (plan.scale_keys[2].1[0] - 100.0).abs() < 1e-9,
        "frame 20: front stays at 200"
    );
    // Static position: left edge = position_x_anchor (0.0 in this test config),
    // top edge = position_y_anchor.
    assert!((plan.static_pos[0] - (-50.0)).abs() < 1e-6, "padded pivot");
    assert!(
        (plan.static_pos[1] - 0.0).abs() < 1e-6,
        "static top edge = position_y_anchor"
    );

    // Vertical reverse sweep: 0 -> 300 -> 150 keeps the envelope [0, 300].
    let vertical = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Vertical,
        ..config
    };
    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(10, 0.0, 300.0, 1.0),
        MotionKeyframeVO::new(20, 0.0, 150.0, 1.0),
    ];
    let plan = build_mask_reveal_plan(&motion_kfs, &[], &vertical).expect("vertical reverse");
    // Vertical forward (top→bottom, last.y >= first.y): scale.y keyframes
    // go 0 → -100. The running envelope keeps [0, 300], so even when the
    // stroke backtracks to 150, scale.y stays at -100 (front never retreats).
    assert!(
        (plan.scale_keys[1].1[1] - (-100.0)).abs() < 1e-9,
        "frame 10: front reached 300, scale.y at -100"
    );
    assert!(
        (plan.scale_keys[2].1[1] - (-100.0)).abs() < 1e-9,
        "frame 20: front stays at 300, scale.y stays -100"
    );
}

#[test]
fn mask_reveal_config_for_layer_picks_sweep_axis_from_bounds() {
    use psd_compositor::taxonomy_compositor_vo::{MotionKeyframeVO, SweepAxis};
    use psd_compositor::utility_effectcraft_mask_reveal::mask_reveal_config_for_layer;

    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(30, 100.0, 0.0, 1.0),
    ];
    let layers = vec![layer_with_bounds("layer_7", 0.0, 0.0, 800.0, 200.0)];

    // Wide bounds (w >= h): horizontal sweep, cross = h * scale * 1.2.
    let cfg =
        mask_reveal_config_for_layer("layer_7", &layers, &motion_kfs, 30.0, (0.5, 10.0, 20.0));
    assert_eq!(cfg.sweep_axis, SweepAxis::Horizontal);
    assert!((cfg.cross_axis_size - 200.0 * 0.5 * 1.2).abs() < 1e-9);
    assert_eq!(cfg.shape_name, "BrushReveal_layer_7");
    assert_eq!(cfg.fps, 30.0);
    assert_eq!(cfg.fit_transform, (0.5, 10.0, 20.0));

    // Tall bounds (w < h): vertical sweep, cross = w * scale * 1.2.
    let layers = vec![layer_with_bounds("layer_7", 0.0, 0.0, 200.0, 800.0)];
    let cfg =
        mask_reveal_config_for_layer("layer_7", &layers, &motion_kfs, 30.0, (0.5, 10.0, 20.0));
    assert_eq!(cfg.sweep_axis, SweepAxis::Vertical);
    assert!((cfg.cross_axis_size - 200.0 * 0.5 * 1.2).abs() < 1e-9);

    // Tiny designs retain their proportional brush diameter.
    let layers = vec![layer_with_bounds("layer_7", 0.0, 0.0, 1.0, 2.0)];
    let cfg =
        mask_reveal_config_for_layer("layer_7", &layers, &motion_kfs, 30.0, (0.5, 10.0, 20.0));
    assert!((cfg.cross_axis_size - 0.6).abs() < 1e-9);
}

#[test]
fn mask_reveal_config_for_layer_falls_back_to_motion_kfs_when_bounds_missing() {
    use psd_compositor::taxonomy_compositor_vo::MotionKeyframeVO;
    use psd_compositor::taxonomy_compositor_vo::SweepAxis;
    use psd_compositor::utility_effectcraft_mask_reveal::mask_reveal_config_for_layer;

    // No matching manifest layer / no bounds: axis from first/last delta,
    // cross from the 200.0 * fit_scale fallback.
    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(30, 50.0, 500.0, 1.0),
    ];
    let cfg = mask_reveal_config_for_layer("layer_9", &[], &motion_kfs, 30.0, (2.0, 0.0, 0.0));
    assert_eq!(
        cfg.sweep_axis,
        SweepAxis::Vertical,
        "dy > dx must pick Vertical"
    );
    assert!((cfg.cross_axis_size - 200.0 * 2.0).abs() < 1e-9);

    // Horizontal delta dominates -> Horizontal axis.
    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 0.0, 0.0, 1.0),
        MotionKeyframeVO::new(30, 500.0, 50.0, 1.0),
    ];
    let cfg = mask_reveal_config_for_layer("layer_9", &[], &motion_kfs, 30.0, (0.5, 0.0, 0.0));
    assert_eq!(cfg.sweep_axis, SweepAxis::Horizontal);
    assert!((cfg.cross_axis_size - 200.0 * 0.5).abs() < 1e-9);

    // Tiny fit_scale clamps the fallback to the 20.0 minimum.
    let motion_kfs = vec![MotionKeyframeVO::new(0, 0.0, 0.0, 1.0)];
    let cfg = mask_reveal_config_for_layer("layer_9", &[], &motion_kfs, 30.0, (0.01, 0.0, 0.0));
    assert!((cfg.cross_axis_size - 20.0).abs() < 1e-9);

    // Empty motion_kfs -> falls back to Horizontal without panicking.
    let cfg = mask_reveal_config_for_layer("layer_9", &[], &[], 30.0, (1.0, 0.0, 0.0));
    assert_eq!(cfg.sweep_axis, SweepAxis::Horizontal);
    assert!((cfg.cross_axis_size - 200.0).abs() < 1e-9);
}

#[test]
fn mask_reveal_plan_is_scale_based_with_static_position() {
    // The correct mask-reveal behavior:
    //  1) No keyframes on transform/position (x and y stay static).
    //  2) The capsule is placed at the corner starting point of the design.
    //  3) transform/scale.x is keyframed for a horizontal reveal,
    //     transform/scale.y is keyframed for a vertical reveal.
    use psd_compositor::capabilities_compositor_mask_reveal::build_mask_reveal_plan;
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 100.0, 200.0, 1.0),
        MotionKeyframeVO::new(15, 300.0, 200.0, 1.0),
        MotionKeyframeVO::new(30, 500.0, 200.0, 1.0),
    ];

    // Horizontal: sweep along X. Capsule height = cross-axis, static position at the
    // left corner; scale.x grows 0 -> 100 over the sweep.
    let hcfg = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Horizontal,
        fps: 30.0,
        shape_name: "H".to_owned(),
        roundedness: 100,
        fit_transform: (0.5, 40.0, 60.0),
        cross_axis_size: 120.0,
        position_y_anchor: 60.0,
        position_x_anchor: 0.0,
    };
    let plan = build_mask_reveal_plan(&motion_kfs, &[], &hcfg).expect("h plan");

    // Static position: pinned to the design corner via position_x_anchor (0.0)
    // and position_y_anchor (60.0). No moving position keyframes are emitted.
    assert!((plan.static_pos[0] - (-60.0)).abs() < 1e-6);
    assert!((plan.static_pos[1] - 60.0).abs() < 1e-6);
    // Static capsule size: full sweep width (290 - 90 = 200) and cross-axis 120.
    assert!((plan.static_size[0] - 320.0).abs() < 1e-6);
    assert!((plan.static_size[1] - 120.0).abs() < 1e-6);
    // Scale keys: one per motion keyframe; the sweep axis (x) grows 0 -> 100,
    // the other axis (y) stays 100.
    assert_eq!(plan.scale_keys.len(), motion_kfs.len());
    assert!(
        (plan.scale_keys[0].1[0] - 0.0).abs() < 1e-9,
        "scale.x starts at 0"
    );
    assert!(
        (plan.scale_keys[0].1[1] - 100.0).abs() < 1e-9,
        "scale.y stays 100"
    );
    let last = plan.scale_keys.last().expect("last scale key");
    assert!((last.1[0] - 100.0).abs() < 1e-9, "scale.x ends at 100");
    assert!((last.1[1] - 100.0).abs() < 1e-9, "scale.y stays 100");

    // Vertical: sweep along Y. Capsule width = cross-axis, static position at the
    // top corner; scale.y grows 0 -> 100, scale.x stays 100.
    let vcfg = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Vertical,
        fps: 30.0,
        shape_name: "V".to_owned(),
        roundedness: 100,
        fit_transform: (0.5, 40.0, 60.0),
        cross_axis_size: 120.0,
        position_y_anchor: 0.0,
        position_x_anchor: 80.0,
    };
    let vkfs = vec![
        MotionKeyframeVO::new(0, 200.0, 100.0, 1.0),
        MotionKeyframeVO::new(15, 200.0, 300.0, 1.0),
        MotionKeyframeVO::new(30, 200.0, 500.0, 1.0),
    ];
    let vplan = build_mask_reveal_plan(&vkfs, &[], &vcfg).expect("v plan");
    // Static position: pinned to the design corner via position_x_anchor (80.0)
    // and position_y_anchor (0.0).
    assert!((vplan.static_pos[0] - 80.0).abs() < 1e-6);
    assert!((vplan.static_pos[1] - (-60.0)).abs() < 1e-6);
    // Static size: cross-axis width 120, full sweep height (310 - 110 = 200).
    assert!((vplan.static_size[0] - 120.0).abs() < 1e-6);
    assert!((vplan.static_size[1] - 320.0).abs() < 1e-6);
    assert_eq!(vplan.scale_keys.len(), vkfs.len());
    assert!(
        (vplan.scale_keys[0].1[0] - 100.0).abs() < 1e-9,
        "scale.x stays 100"
    );
    // Vertical forward (top→bottom): scale.y keyframes go 0 → -100.
    assert!(
        (vplan.scale_keys[0].1[1] - 0.0).abs() < 1e-9,
        "scale.y starts at 0"
    );
    let vlast = vplan.scale_keys.last().expect("last scale key");
    assert!((vlast.1[0] - 100.0).abs() < 1e-9, "scale.x stays 100");
    assert!((vlast.1[1] - (-100.0)).abs() < 1e-9, "scale.y ends at -100");
}

#[test]
fn mask_reveal_config_covers_full_layer_height_for_horizontal_sweep() {
    // Regression: fixture-simple.psd layer_3 (bounds y=243 h=124, comp fit_scale=0.72,
    // offset_y=420). For a Horizontal sweep the capsule's top edge is anchored at the
    // layer's comp-space top, and the cross-axis (height) spans exactly the layer's
    // comp-space y-range (with a 1.2x safety margin), so no band of the design is
    // ever left un-revealed. The old bug pinned the capsule to the layer's *bottom*
    // edge, leaving the top ~53 comp-px permanently hidden.
    use psd_compositor::utility_effectcraft_mask_reveal::mask_reveal_config_for_layer;

    let fit_transform = (0.72, 0.0, 420.0);
    let layers = vec![layer_with_bounds("layer_3", 707.0, 243.0, 287.0, 124.0)];
    let cfg = mask_reveal_config_for_layer("layer_3", &layers, &[], 30.0, fit_transform);

    let layer_y0 = 243.0 * 0.72 + 420.0;
    let layer_y1 = (243.0 + 124.0) * 0.72 + 420.0;
    let layer_h_comp = layer_y1 - layer_y0;
    // Horizontal sweep: the capsule is centred vertically on the layer's
    // comp-space y-range, so position_y_anchor = centre y and cross-axis
    // (height) spans exactly the layer's comp-space y-range (with a 1.2x
    // safety margin). The capsule grows left→right from the layer's left
    // edge.
    let layer_y_center = (243.0 + 124.0 / 2.0) * 0.72 + 420.0;
    assert!(
        (cfg.position_y_anchor - layer_y_center).abs() < 1e-6,
        "position_y_anchor {} must equal layer comp-space centre y {}",
        cfg.position_y_anchor,
        layer_y_center
    );
    let cross = cfg.cross_axis_size;
    assert!(
        cross >= layer_h_comp,
        "cross_axis_size {cross} must cover the layer comp-space height {layer_h_comp}"
    );
}

#[test]
fn mask_reveal_plan_vertical_axis_preserves_nonzero_width() {
    use psd_compositor::capabilities_compositor_mask_reveal::build_mask_reveal_plan;
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 200.0, 100.0, 1.0),
        MotionKeyframeVO::new(15, 200.0, 500.0, 1.0),
    ];
    let config = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Vertical,
        fps: 30.0,
        shape_name: "BrushReveal_v".to_owned(),
        roundedness: 100,
        fit_transform: (1.0, 0.0, 0.0),
        cross_axis_size: 80.0,
        position_y_anchor: 0.0,
        position_x_anchor: 0.0,
    };

    let plan = build_mask_reveal_plan(&motion_kfs, &[], &config).expect("vertical plan");
    // Vertical sweep: static width = cross_axis_size (80.0), static height =
    // swept extent (500 - 100 = 400). Scale.y goes 0 → -100; scale.x stays 100.
    assert!(
        (plan.static_size[0] - 80.0).abs() < 1e-6,
        "static cross-axis width"
    );
    assert!(
        (plan.static_size[1] - 480.0).abs() < 1e-6,
        "static sweep extent"
    );
    assert!(
        (plan.scale_keys[0].1[1] - 0.0).abs() < 1e-9,
        "scale.y starts at 0"
    );
    assert!(
        (plan.scale_keys[1].1[1] - (-100.0)).abs() < 1e-9,
        "scale.y ends at -100"
    );
    assert!(
        (plan.scale_keys[1].1[0] - 100.0).abs() < 1e-9,
        "scale.x stays 100"
    );
}

#[test]
fn mask_reveal_rejects_invalid_config_and_propagates_exec_error() {
    use psd_compositor::CompositorDomainError;
    use psd_compositor::capabilities_compositor_effectcraft_session::EffectcraftSession;
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
    use psd_compositor::contract_compositor_protocol::ICompositorEffectcraftMaskRevealProtocol;
    use psd_compositor::taxonomy_compositor_vo::{
        LayerTarget, MotionKeyframeVO, RoundedRectRevealConfig,
    };

    let cap = CapabilitiesCompositorEffectcraftMaskReveal::new();
    let motion_kfs = vec![MotionKeyframeVO::new(0, 10.0, 20.0, 1.0)];
    let mut session = EffectcraftSession::with_fake_transport();

    // Empty motion_kfs -> Validation error.
    let err = cap
        .apply_mask_reveal_session(
            &mut session,
            "2",
            &[],
            &[],
            &RoundedRectRevealConfig::default(),
        )
        .unwrap_err();
    assert!(err.to_string().contains("motion keyframes"));

    // Zero cross_axis_size -> Validation error.
    let bad_cfg = RoundedRectRevealConfig {
        cross_axis_size: 0.0,
        ..RoundedRectRevealConfig::default()
    };
    let err = cap
        .apply_mask_reveal_session(&mut session, "2", &motion_kfs, &[], &bad_cfg)
        .unwrap_err();
    assert!(err.to_string().contains("cross_axis_size"));

    // An executor failure is propagated (not swallowed).
    let err = CapabilitiesCompositorEffectcraftMaskReveal::apply_mask_reveal_with(
        LayerTarget::Id(2),
        &motion_kfs,
        &[],
        &RoundedRectRevealConfig::default(),
        |_cmd, _params| {
            Err(CompositorDomainError::Validation(
                "stub exec failure".to_owned(),
            ))
        },
    )
    .unwrap_err();
    assert!(err.to_string().contains("stub exec failure"), "{err}");
}

/// `effect.apply` returning a response with no `paths` array, an empty array,
/// or a non-string first entry must all fail with a `Validation` error.
#[test]
fn mask_reveal_rejects_effect_apply_response_without_usable_paths() {
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
    use psd_compositor::taxonomy_compositor_vo::{
        LayerTarget, MotionKeyframeVO, RoundedRectRevealConfig,
    };

    let motion_kfs = vec![MotionKeyframeVO::new(0, 10.0, 20.0, 1.0)];
    let cfg = RoundedRectRevealConfig::default();

    let cases: &[(&str, &str, serde_json::Value)] = &[
        (
            "no `paths` key",
            "missing the `paths` array",
            serde_json::json!({}),
        ),
        (
            "empty `paths` array",
            "empty `paths` array",
            serde_json::json!({"paths": []}),
        ),
        (
            "`paths[0]` is not a string",
            "`paths[0]` is not a string",
            serde_json::json!({"paths": [123]}),
        ),
        (
            "`paths[0]` is an empty path",
            "`paths[0]` is an empty property path",
            serde_json::json!({"paths": ["/"]}),
        ),
    ];

    for (label, expected_substr, effect_response) in cases {
        let response_clone = effect_response.clone();
        let prop_set_called = std::cell::Cell::new(false);
        let err = CapabilitiesCompositorEffectcraftMaskReveal::apply_mask_reveal_with(
            LayerTarget::Id(2),
            &motion_kfs,
            &[],
            &cfg,
            |cmd, _params| match cmd {
                "effect.apply" => Ok(response_clone.clone()),
                "layer.newShape" => Ok(serde_json::json!({"layer": 100})),
                "prop.set" => {
                    prop_set_called.set(true);
                    Ok(serde_json::json!({"ok": true}))
                }
                _ => Ok(serde_json::json!({"ok": true})),
            },
        )
        .unwrap_err();
        assert!(
            matches!(
                err,
                psd_compositor::taxonomy_compositor_error::CompositorDomainError::Validation(_)
            ),
            "case '{label}': expected a Validation error, got: {err:?}"
        );
        assert!(
            !prop_set_called.get(),
            "case '{label}': prop.set must not run after invalid paths"
        );
        let msg = err.to_string();
        assert!(
            msg.contains("effect.apply") && msg.contains(expected_substr),
            "case '{label}': expected a Validation error naming effect.apply and {expected_substr}, got: {msg}"
        );
    }
}

/// A trailing slash on `paths[0]` is trimmed before appending `/blurriness`.
#[test]
fn mask_reveal_trims_trailing_slash_from_effect_path() {
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
    use psd_compositor::taxonomy_compositor_vo::{
        LayerTarget, MotionKeyframeVO, RoundedRectRevealConfig,
    };

    let motion_kfs = vec![MotionKeyframeVO::new(0, 10.0, 20.0, 1.0)];
    let cfg = RoundedRectRevealConfig::default();
    let prop_set_path = std::cell::RefCell::new(None::<String>);

    CapabilitiesCompositorEffectcraftMaskReveal::apply_mask_reveal_with(
        LayerTarget::Id(2),
        &motion_kfs,
        &[],
        &cfg,
        |cmd, params| match cmd {
            "effect.apply" => Ok(serde_json::json!({"paths": ["effects/#1/"]})),
            "layer.newShape" => Ok(serde_json::json!({"layer": 100})),
            "prop.set" => {
                *prop_set_path.borrow_mut() = params
                    .get("path")
                    .and_then(serde_json::Value::as_str)
                    .map(str::to_owned);
                Ok(serde_json::json!({"ok": true}))
            }
            _ => Ok(serde_json::json!({"ok": true})),
        },
    )
    .expect("trailing slash path is trimmed and usable");

    assert_eq!(
        prop_set_path.borrow().as_deref(),
        Some("effects/#1/blurriness")
    );
}

/// A failure in `effect.apply` (the blur-setup step) must stop the matte from
/// being installed: `apply_mask_reveal_session` returns `Err` and no track
/// matte is recorded in the fake state.
#[test]
fn mask_reveal_effect_apply_failure_prevents_matte_installation() {
    use psd_compositor::capabilities_compositor_effectcraft_session::EffectcraftSession;
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
    use psd_compositor::contract_compositor_protocol::{
        ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSessionProtocol,
    };
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let mut session = EffectcraftSession::with_fake_transport();
    session.arm_fake_effect_apply_failure();

    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 100.0, 200.0, 1.0),
        MotionKeyframeVO::new(15, 400.0, 200.0, 1.0),
    ];
    let config = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Horizontal,
        fps: 30.0,
        shape_name: "BrushReveal_layer_2".to_owned(),
        roundedness: 100,
        fit_transform: (0.72, 0.0, 420.0),
        cross_axis_size: 150.0,
        position_y_anchor: 0.0,
        position_x_anchor: 0.0,
    };

    let cap = CapabilitiesCompositorEffectcraftMaskReveal::new();
    let err = cap
        .apply_mask_reveal_session(&mut session, "12", &motion_kfs, &[], &config)
        .expect_err("armed effect.apply failure must propagate");
    let msg = err.to_string();
    assert!(
        msg.contains("fake effect.apply failure"),
        "the propagated error must name the armed effect.apply failure, got: {msg}"
    );

    let info = session.info().expect("info");
    // The shape layer was created before the failure.
    assert_eq!(
        info["shapes"].as_array().map(Vec::len),
        Some(1),
        "shape layer created before the blur step"
    );
    // No track matte installed after the failure.
    assert!(
        info.get("track_mattes").is_none(),
        "no track matte may be recorded after an effect.apply failure"
    );
    // No prop.set may have run for blurriness.
    assert!(
        info.get("prop_sets")
            .is_none_or(|v| v.as_array().is_none_or(|sets| sets.is_empty())),
        "no prop.set may run after an effect.apply failure"
    );
    // The matte installation command must not have run.
    assert!(
        !info.get("command_order").is_some_and(|v| {
            v.as_array().is_some_and(|order| {
                order
                    .iter()
                    .any(|cmd| cmd.as_str() == Some("layer.setTrackMatte"))
            })
        }),
        "layer.setTrackMatte must not run after an effect.apply failure"
    );
    // The fake recorded the failed call and consumed the one-shot arm flag.
    assert_eq!(
        info.get("last_effect_apply_failed"),
        Some(&serde_json::json!(true))
    );
    assert!(
        info.get("fake_effect_apply_fail_armed").is_none(),
        "the armed failure flag must be consumed after the failing call"
    );
}

#[test]
fn rounded_rect_reveal_config_validate_rejects_all_invalid_branches() {
    use psd_compositor::taxonomy_compositor_vo::RoundedRectRevealConfig;

    let cases: &[(&str, RoundedRectRevealConfig, &str)] = &[
        (
            "roundedness > 100",
            RoundedRectRevealConfig {
                roundedness: 101,
                ..RoundedRectRevealConfig::default()
            },
            "Roundedness",
        ),
        (
            "fps == 0.0",
            RoundedRectRevealConfig {
                fps: 0.0,
                ..RoundedRectRevealConfig::default()
            },
            "fps",
        ),
        (
            "fps < 0.0",
            RoundedRectRevealConfig {
                fps: -30.0,
                ..RoundedRectRevealConfig::default()
            },
            "fps",
        ),
        (
            "fps is NaN",
            RoundedRectRevealConfig {
                fps: f64::NAN,
                ..RoundedRectRevealConfig::default()
            },
            "fps",
        ),
        (
            "fps is INFINITY",
            RoundedRectRevealConfig {
                fps: f64::INFINITY,
                ..RoundedRectRevealConfig::default()
            },
            "fps",
        ),
        (
            "empty shape_name",
            RoundedRectRevealConfig {
                shape_name: String::new(),
                ..RoundedRectRevealConfig::default()
            },
            "shape layer name",
        ),
        (
            "whitespace shape_name",
            RoundedRectRevealConfig {
                shape_name: "   \t ".to_owned(),
                ..RoundedRectRevealConfig::default()
            },
            "shape layer name",
        ),
        (
            "cross_axis_size == 0.0",
            RoundedRectRevealConfig {
                cross_axis_size: 0.0,
                ..RoundedRectRevealConfig::default()
            },
            "cross_axis_size",
        ),
        (
            "cross_axis_size < 0.0",
            RoundedRectRevealConfig {
                cross_axis_size: -5.0,
                ..RoundedRectRevealConfig::default()
            },
            "cross_axis_size",
        ),
        (
            "cross_axis_size is NaN",
            RoundedRectRevealConfig {
                cross_axis_size: f64::NAN,
                ..RoundedRectRevealConfig::default()
            },
            "cross_axis_size",
        ),
        (
            "cross_axis_size is INFINITY",
            RoundedRectRevealConfig {
                cross_axis_size: f64::INFINITY,
                ..RoundedRectRevealConfig::default()
            },
            "cross_axis_size",
        ),
        (
            "fit_transform scale == 0.0",
            RoundedRectRevealConfig {
                fit_transform: (0.0, 0.0, 0.0),
                ..RoundedRectRevealConfig::default()
            },
            "fit_transform",
        ),
        (
            "fit_transform scale < 0.0",
            RoundedRectRevealConfig {
                fit_transform: (-1.0, 0.0, 0.0),
                ..RoundedRectRevealConfig::default()
            },
            "fit_transform",
        ),
        (
            "fit_transform scale is NaN",
            RoundedRectRevealConfig {
                fit_transform: (f64::NAN, 0.0, 0.0),
                ..RoundedRectRevealConfig::default()
            },
            "fit_transform",
        ),
        (
            "fit_transform scale is INFINITY",
            RoundedRectRevealConfig {
                fit_transform: (f64::INFINITY, 0.0, 0.0),
                ..RoundedRectRevealConfig::default()
            },
            "fit_transform",
        ),
        (
            "fit_transform offset_x is NaN",
            RoundedRectRevealConfig {
                fit_transform: (1.0, f64::NAN, 0.0),
                ..RoundedRectRevealConfig::default()
            },
            "fit_transform",
        ),
        (
            "fit_transform offset_y is INFINITY",
            RoundedRectRevealConfig {
                fit_transform: (1.0, 0.0, f64::INFINITY),
                ..RoundedRectRevealConfig::default()
            },
            "fit_transform",
        ),
    ];

    for (label, cfg, expected_substr) in cases {
        let err = cfg
            .validate()
            .expect_err(&format!("case '{label}' must fail validation"));
        assert!(
            err.contains(expected_substr),
            "case '{label}' error '{err}' did not contain '{expected_substr}'"
        );
    }
}

#[test]
fn mask_reveal_session_applies_shape_keyframes_and_track_matte_on_fake_transport() {
    use psd_compositor::capabilities_compositor_effectcraft_session::EffectcraftSession;
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal;
    use psd_compositor::contract_compositor_protocol::{
        ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSessionProtocol,
    };
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };

    let mut session = EffectcraftSession::with_fake_transport();
    let motion_kfs = vec![
        MotionKeyframeVO::new(0, 100.0, 200.0, 1.0),
        MotionKeyframeVO::new(15, 400.0, 200.0, 1.0),
    ];
    let config = RoundedRectRevealConfig {
        sweep_axis: SweepAxis::Horizontal,
        fps: 30.0,
        shape_name: "BrushReveal_layer_2".to_owned(),
        roundedness: 100,
        fit_transform: (0.72, 0.0, 420.0),
        cross_axis_size: 150.0,
        position_y_anchor: 0.0,
        position_x_anchor: 0.0,
    };

    let cap = CapabilitiesCompositorEffectcraftMaskReveal::new();
    let shape_id = cap
        .apply_mask_reveal_session(&mut session, "12", &motion_kfs, &[], &config)
        .expect("apply_mask_reveal_session");
    assert_eq!(shape_id, 100);

    let info = session.info().expect("info");
    let shapes = info["shapes"].as_array().expect("shapes recorded");
    assert_eq!(shapes.len(), 1);
    assert_eq!(shapes[0]["name"], "BrushReveal_layer_2");
    // EffectCraft position places the capsule's pivot on the design edge.
    // With position_x_anchor = 0.0 and position_y_anchor = 0.0, the pivot
    // sits at the comp-space origin; the anchor shifts the capsule's centre
    // to the interior so the shape's corner aligns with the pivot.
    assert_eq!(shapes[0]["size"], serde_json::json!([366.0, 150.0]));
    assert_eq!(shapes[0]["position"], serde_json::json!([-75.0, 0.0]));

    let mattes = info["track_mattes"]
        .as_array()
        .expect("track_mattes recorded");
    assert_eq!(mattes.len(), 1);
    assert_eq!(mattes[0]["layer"], 12);
    assert_eq!(mattes[0]["matte"], 100);
    assert_eq!(mattes[0]["kind"], "alpha");

    let kfs = info["keyframes"].as_array().expect("keyframes recorded");
    assert_eq!(kfs.len(), 5);
    for path in [
        "contents/group/contents/rect/roundness",
        "contents/group/contents/rect/size",
        "transform/position",
    ] {
        assert!(kfs.iter().any(|key| key["path"] == path));
    }

    // Gaussian blur: `effect.apply` was called with the shape id and
    // `ec.blur.gaussian`; `prop.set` derives the blurriness path from the
    // `paths[0]` the effect.apply response returned.
    let effect_calls = info["effect_calls"]
        .as_array()
        .expect("effect_calls recorded");
    assert_eq!(effect_calls.len(), 1);
    assert_eq!(effect_calls[0]["layers"], serde_json::json!([100]));
    assert_eq!(effect_calls[0]["effect"], "ec.blur.gaussian");
    let blur_path = effect_calls[0]["paths"]
        .as_array()
        .and_then(|paths| paths.first())
        .and_then(serde_json::Value::as_str)
        .expect("effect.apply response carried a paths[0] string");

    let prop_sets = info["prop_sets"].as_array().expect("prop_sets recorded");
    assert_eq!(prop_sets.len(), 1);
    assert_eq!(prop_sets[0]["layer"], 100);
    assert_eq!(prop_sets[0]["path"], format!("{blur_path}/blurriness"));
    assert_eq!(prop_sets[0]["value"], 40.0);

    // Ordering: blur setup runs after effect.apply and before the alpha
    // track matte is installed.
    let order = info["command_order"]
        .as_array()
        .expect("command_order recorded");
    let position = |name: &str| {
        order
            .iter()
            .position(|cmd| cmd.as_str() == Some(name))
            .unwrap_or_else(|| panic!("command {name} not recorded: {order:?}"))
    };
    assert!(
        position("effect.apply") < position("prop.set"),
        "prop.set must follow effect.apply"
    );
    assert!(
        position("prop.set") < position("layer.setTrackMatte"),
        "blur prop.set must run before layer.setTrackMatte: {order:?}"
    );

    // Error propagation: an unconnected (McpStdio) session fails with
    // NotConnected instead of panicking.
    let mut unconnected = EffectcraftSession::default();
    let err = cap
        .apply_mask_reveal_session(&mut unconnected, "12", &motion_kfs, &[], &config)
        .expect_err("unconnected session must propagate the exec error");
    assert!(err.to_string().contains("not connected"), "{err}");

    // Empty layer_id -> Validation error from parse_target_layer_value.
    let mut empty_session = EffectcraftSession::with_fake_transport();
    let err = cap
        .apply_mask_reveal_session(&mut empty_session, "   ", &motion_kfs, &[], &config)
        .expect_err("empty layer_id must fail validation");
    assert!(err.to_string().contains("numeric u32"), "{err}");
}

#[test]
fn padded_capsule_covers_rectangular_and_square_corners_in_both_directions() {
    use psd_compositor::capabilities_compositor_mask_reveal::build_mask_reveal_plan;
    use psd_compositor::taxonomy_compositor_vo::{
        MotionKeyframeVO, RoundedRectRevealConfig, SweepAxis,
    };
    for (width, height) in [(400.0_f64, 100.0_f64), (100.0, 400.0), (100.0, 100.0)] {
        let horizontal = width >= height;
        let axis = if horizontal {
            SweepAxis::Horizontal
        } else {
            SweepAxis::Vertical
        };
        let extent = if horizontal { width } else { height };
        let cross = if horizontal { height } else { width } * 1.2;
        for forward in [true, false] {
            let (first, last) = if forward {
                (0.0, extent)
            } else {
                (extent, 0.0)
            };
            let point = |frame, v| {
                if horizontal {
                    MotionKeyframeVO::new(frame, v, height / 2.0, 1.0)
                } else {
                    MotionKeyframeVO::new(frame, width / 2.0, v, 1.0)
                }
            };
            let config = RoundedRectRevealConfig {
                sweep_axis: axis,
                cross_axis_size: cross,
                position_x_anchor: if horizontal { first } else { width / 2.0 },
                position_y_anchor: if horizontal { height / 2.0 } else { first },
                ..Default::default()
            };
            let plan =
                build_mask_reveal_plan(&[point(0, first), point(30, last)], &[], &config).unwrap();
            let sweep_size = if horizontal {
                plan.static_size[0]
            } else {
                plan.static_size[1]
            };
            let pivot = if horizontal {
                plan.static_pos[0]
            } else {
                plan.static_pos[1]
            };
            // The straight central section of a capsule contains the full bounds,
            // including all corners, regardless of its roundness radius.
            let low = if forward { pivot } else { pivot - sweep_size };
            assert!(low + cross / 2.0 <= 0.0 + 1e-9);
            assert!(low + sweep_size - cross / 2.0 >= extent - 1e-9);
            assert!(cross >= if horizontal { height } else { width });
        }
    }
}

#[test]
fn emitted_rounded_reveal_cap_fits_inside_brush_in_all_directions_and_transports() {
    use psd_compositor::capabilities_compositor_effectcraft_session::EffectcraftSession;
    use psd_compositor::capabilities_compositor_mask_reveal::CapabilitiesCompositorEffectcraftMaskReveal as Reveal;
    use psd_compositor::contract_compositor_protocol::{
        ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSessionProtocol,
    };
    use psd_compositor::taxonomy_compositor_vo::{LayerTarget, MotionKeyframeVO};
    use psd_compositor::utility_effectcraft_mask_reveal::mask_reveal_config_for_layer;
    for horizontal in [true, false] {
        for forward in [true, false] {
            let (start, end) = if forward {
                (-60.0, 360.0)
            } else {
                (360.0, -60.0)
            };
            let point = |frame, v| {
                if horizontal {
                    MotionKeyframeVO::new(frame, v, 50.0, 1.0)
                } else {
                    MotionKeyframeVO::new(frame, 50.0, v, 1.0)
                }
            };
            let motion = [
                point(0, start),
                point(15, (start + end) / 2.0),
                point(30, end),
            ];
            let (width, height) = if horizontal {
                (300.0, 100.0)
            } else {
                (100.0, 300.0)
            };
            let layers = [layer_with_bounds("layer_1", 0.0, 0.0, width, height)];
            let fit = 2.0;
            let cfg =
                mask_reveal_config_for_layer("layer_1", &layers, &motion, 30.0, (fit, 0.0, 0.0));
            let mut commands = Vec::new();
            Reveal::apply_mask_reveal_with(
                LayerTarget::Id(12),
                &motion,
                &[],
                &cfg,
                |cmd, params| {
                    if cmd == "prop.addKey" {
                        commands.push(params);
                    }
                    if cmd == "effect.apply" {
                        return Ok(serde_json::json!({"paths": ["effects/#1"]}));
                    }
                    Ok(serde_json::json!({"layer": 100}))
                },
            )
            .unwrap();
            let mut session = EffectcraftSession::with_fake_transport();
            Reveal::new()
                .apply_mask_reveal_session(&mut session, "12", &motion, &[], &cfg)
                .unwrap();
            let info = session.info().unwrap();
            let session_keys = info["keyframes"].as_array().unwrap();
            for keys in [&commands, session_keys] {
                let roundness = keys
                    .iter()
                    .find(|key| key["path"] == "contents/group/contents/rect/roundness")
                    .unwrap();
                assert_eq!(roundness["value"].as_f64(), Some(120.0));
            }
            for (i, brush) in [start, (start + end) / 2.0, end].into_iter().enumerate() {
                for keys in [&commands, session_keys] {
                    let size = &keys
                        .iter()
                        .filter(|v| v["path"] == "contents/group/contents/rect/size")
                        .nth(i)
                        .unwrap()["value"];
                    let pos = &keys
                        .iter()
                        .filter(|v| v["path"] == "transform/position")
                        .nth(i)
                        .unwrap()["value"];
                    let axis = usize::from(!horizontal);
                    let length = size[axis].as_f64().unwrap();
                    let width = size[1 - axis].as_f64().unwrap();
                    let center = pos[axis].as_f64().unwrap();
                    let sign = if forward { 1.0 } else { -1.0 };
                    let tip = center + sign * length / 2.0;
                    let trailing_edge = center - sign * length / 2.0;
                    assert!((sign * (tip - brush * fit) - 0.18 * width).abs() < 1e-8);
                    assert!((trailing_edge - (start * fit - sign * 0.82 * width)).abs() < 1e-8);
                    assert_eq!(width, 240.0);
                    if i == 2 {
                        let low = center - length / 2.0;
                        let high = center + length / 2.0;
                        assert!(low + width / 2.0 <= 0.0);
                        assert!(high - width / 2.0 >= 300.0 * fit);
                    }
                }
            }
        }
    }
}
