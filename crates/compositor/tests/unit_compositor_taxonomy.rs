//! Unit tests for `psd-compositor` taxonomy VO modules (extracted from `src/taxonomy_*.rs`).

mod design_mockup_vo {
    use std::path::{Path, PathBuf};

    use psd_compositor::taxonomy_design_mockup_vo::{
        MotionKeyframeIndex, keyframe_from_index, texture_path_for, validated_motion_keyframe_index,
    };
    use serde_json::Value;

    fn animator_layer() -> Value {
        serde_json::json!({
            "motion_keyframes": [
                {"frame": 0, "x": 10.0, "y": 20.0},
                {"frame": 5, "x": 50.0, "y": 60.0},
                {"frame": 10, "x": 90.0, "y": 100.0}
            ]
        })
    }

    #[test]
    fn validated_motion_keyframe_index_ordered() {
        let index = validated_motion_keyframe_index(&animator_layer()).unwrap();
        assert_eq!(index.frames, vec![0, 5, 10]);
        assert!(index.ordered);
    }

    #[test]
    fn keyframe_from_index_selects_latest_at_or_before() {
        let index = validated_motion_keyframe_index(&animator_layer()).unwrap();
        let key = keyframe_from_index(&index, 7).unwrap();
        assert_eq!(key["x"], 50.0);
        assert_eq!(keyframe_from_index(&index, 0).unwrap()["x"], 10.0);
        assert_eq!(keyframe_from_index(&index, 11).unwrap()["x"], 90.0);
        assert!(keyframe_from_index(&index, 0usize).is_some());
    }

    #[test]
    fn keyframe_from_index_returns_none_before_first() {
        let index = MotionKeyframeIndex::default();
        assert!(keyframe_from_index(&index, 0).is_none());
        let index = MotionKeyframeIndex {
            frames: vec![5],
            keyframes: vec![serde_json::json!({"x": 1.0})],
            ordered: true,
        };
        assert!(keyframe_from_index(&index, 4).is_none());
        assert_eq!(keyframe_from_index(&index, 5).unwrap()["x"], 1.0);
    }

    #[test]
    fn texture_path_uses_layer_id() {
        assert_eq!(
            texture_path_for(Path::new("/tmp/tex"), "layer_3"),
            PathBuf::from("/tmp/tex/layer_3.png")
        );
    }
}

mod compositor_cache_vo {
    use psd_compositor::taxonomy_compositor_cache_vo::{
        ByteBoundedLru, animation_type_of, is_layer_active_at_frame,
    };
    use psd_shared::taxonomy_common_vo::as_float;

    #[test]
    fn as_float_falls_back_to_default() {
        assert_eq!(as_float(None, 1.5), 1.5);
        let json = serde_json::json!({"x": 2});
        assert_eq!(as_float(json.get("x"), 1.5), 2.0);
    }

    #[test]
    fn animation_type_of_lowercases() {
        let layer = serde_json::json!({"animation_type": "Brush"});
        assert_eq!(animation_type_of(&layer), "brush");
    }

    #[test]
    fn byte_bounded_lru_evicts_by_count_and_bytes() {
        let mut cache: ByteBoundedLru<String, String> =
            ByteBoundedLru::new(2, 100, |v: &String| v.len());
        cache.store("a".into(), "aa".into());
        cache.store("b".into(), "bb".into());
        cache.store("c".into(), "cc".into());
        assert_eq!(cache.len(), 2);
        assert!(cache.lookup(&"a".to_string()).is_none());
        assert!(cache.lookup(&"c".to_string()).is_some());
    }

    #[test]
    fn is_layer_active_at_frame_checks_window() {
        let layer = serde_json::json!({
            "animation_type": "drag",
            "visible_range": [3, 7]
        });
        assert!(is_layer_active_at_frame(&layer, 5));
        assert!(!is_layer_active_at_frame(&layer, 8));
        let still = serde_json::json!({"animation_type": "none"});
        assert!(!is_layer_active_at_frame(&still, 5));
    }
}

mod compositor_warp_utility {
    use psd_compositor::taxonomy_compositor_scene_vo::{CameraState, Vector3};
    use psd_compositor::taxonomy_compositor_vo::IDENTITY;
    use psd_compositor::utility_software_rasterizer::{
        look_at, perspective, project_layer_corners, scale, translation, view_projection,
    };

    #[test]
    fn identity_translation_scale_produces_expected_product() {
        let t = translation(&Vector3::new(1.0, 2.0, 3.0));
        assert_eq!(t[0][3], 1.0);
        assert_eq!(t[1][3], 2.0);
        assert_eq!(t[2][3], 3.0);
        let s = scale(&Vector3::new(2.0, 3.0, 4.0));
        assert_eq!(s[0][0], 2.0);
        assert_eq!(s[1][1], 3.0);
        assert_eq!(s[2][2], 4.0);
    }

    #[test]
    fn project_layer_corners_returns_bbox_in_canvas() {
        let mvp = IDENTITY;
        let (points, bbox) = project_layer_corners(&mvp, 100, 100);
        assert_eq!(points.len(), 4);
        let bbox = bbox.expect("unit quad must project into a 100x100 canvas");
        assert_eq!(bbox.width, 50.0);
        assert_eq!(bbox.height, 50.0);
    }

    #[test]
    fn project_layer_corners_outside_canvas_returns_none() {
        // Push the quad far behind the near plane so its projected screen
        // points fall outside the canvas.
        let outside = [
            [1.0, 0.0, 0.0, -10.0],
            [0.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
        ];
        let (_, bbox) = project_layer_corners(&outside, 100, 100);
        assert!(bbox.is_none(), "fully outside canvas must clip to None");
    }

    #[test]
    fn perspective_and_look_at_are_finite() {
        let camera = CameraState::canonical();
        let view = look_at(&camera);
        let proj = perspective(&camera, (100, 100));
        assert_eq!(view[3][3], 1.0);
        assert_eq!(proj[0][0], proj[1][1]);
        let vp = view_projection(&camera, (100, 100));
        assert!(vp[0][0].is_finite() && vp[3][3].is_finite());
    }
}

mod compositor_blend_vo {
    use image::{ImageBuffer, Rgba};
    use psd_compositor::taxonomy_compositor_blend_vo::blend_nonnormal;

    fn solid(r: u8, g: u8, b: u8, a: u8) -> ImageBuffer<Rgba<u8>, Vec<u8>> {
        ImageBuffer::from_fn(2, 2, |_, _| Rgba([r, g, b, a]))
    }

    #[test]
    fn multiply_black_over_white_yields_black() {
        let base = solid(255, 255, 255, 255);
        let overlay = solid(0, 0, 0, 255);
        let out = blend_nonnormal(&base, &overlay, "multiply").unwrap();
        assert_eq!(out.get_pixel(0, 0), &Rgba([0, 0, 0, 255]));
    }

    #[test]
    fn screen_white_over_black_yields_white() {
        let base = solid(0, 0, 0, 255);
        let overlay = solid(255, 255, 255, 255);
        let out = blend_nonnormal(&base, &overlay, "screen").unwrap();
        assert_eq!(out.get_pixel(0, 0), &Rgba([255, 255, 255, 255]));
    }

    #[test]
    fn overlay_mid_gray_preserves_mid_gray() {
        let base = solid(128, 128, 128, 255);
        let overlay = solid(128, 128, 128, 255);
        let out = blend_nonnormal(&base, &overlay, "overlay").unwrap();
        assert_eq!(out.get_pixel(0, 0), &Rgba([128, 128, 128, 255]));
    }

    #[test]
    fn color_burn_black_over_white_preserves_white_and_mid_gray_yields_black() {
        let white_base = solid(255, 255, 255, 255);
        let overlay = solid(0, 0, 0, 255);
        let white_out = blend_nonnormal(&white_base, &overlay, "color_burn").unwrap();
        assert_eq!(white_out.get_pixel(0, 0), &Rgba([255, 255, 255, 255]));

        let gray_base = solid(128, 128, 128, 255);
        let gray_out = blend_nonnormal(&gray_base, &overlay, "color_burn").unwrap();
        assert_eq!(gray_out.get_pixel(0, 0), &Rgba([0, 0, 0, 255]));
    }

    #[test]
    fn unknown_mode_returns_error() {
        let base = solid(128, 128, 128, 255);
        let overlay = solid(128, 128, 128, 255);
        assert!(blend_nonnormal(&base, &overlay, "unknown").is_err());
    }

    #[test]
    fn size_mismatch_returns_error() {
        let base = ImageBuffer::from_fn(2, 2, |_, _| Rgba([128, 128, 128, 255]));
        let overlay = ImageBuffer::from_fn(3, 3, |_, _| Rgba([128, 128, 128, 255]));
        assert!(blend_nonnormal(&base, &overlay, "multiply").is_err());
    }
}
