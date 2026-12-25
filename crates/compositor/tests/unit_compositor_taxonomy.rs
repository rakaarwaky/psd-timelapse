//! Unit tests for `psd-compositor` taxonomy VO modules (extracted from `src/taxonomy_*.rs`).

mod compositor_cache_vo {
    use psd_shared::taxonomy_common_vo::as_float;

    #[test]
    fn as_float_falls_back_to_default() {
        assert_eq!(as_float(None, 1.5), 1.5);
        let json = serde_json::json!({"x": 2});
        assert_eq!(as_float(json.get("x"), 1.5), 2.0);
    }

    #[test]
    fn byte_bounded_lru_evicts_lru_entries() {
        use psd_compositor::taxonomy_compositor_cache_vo::ByteBoundedLru;

        let mut cache: ByteBoundedLru<&str, String> = ByteBoundedLru::new(3, 1024, |v| v.len());
        cache.store("a", "aaaa".to_owned());
        cache.store("b", "bbbb".to_owned());
        cache.store("c", "cccc".to_owned());
        assert_eq!(cache.len(), 3);

        // "a" is LRU — inserting "d" evicts it.
        cache.store("d", "dddd".to_owned());
        assert_eq!(cache.len(), 3);
        assert!(cache.lookup(&"a").is_none());
        assert!(cache.lookup(&"d").is_some());
    }

    #[test]
    fn byte_bounded_lru_is_empty_after_new() {
        use psd_compositor::taxonomy_compositor_cache_vo::ByteBoundedLru;

        let mut cache: ByteBoundedLru<&str, String> = ByteBoundedLru::new(2, 256, |v| v.len());
        assert!(cache.is_empty());
        cache.store("k", "v".to_owned());
        assert!(!cache.is_empty());
    }
}

mod compositor_blend_vo {
    use psd_compositor::taxonomy_compositor_blend_vo::BlendMode;

    #[test]
    fn parse_accepts_all_four_modes() {
        assert_eq!(BlendMode::parse("multiply"), Ok(BlendMode::Multiply));
        assert_eq!(BlendMode::parse("screen"), Ok(BlendMode::Screen));
        assert_eq!(BlendMode::parse("overlay"), Ok(BlendMode::Overlay));
        assert_eq!(BlendMode::parse("color_burn"), Ok(BlendMode::ColorBurn));
    }

    #[test]
    fn parse_rejects_unknown_mode() {
        let err = BlendMode::parse("invalid_mode").unwrap_err();
        assert!(err.contains("invalid_mode"));
        assert!(err.contains("multiply"));
        assert!(err.contains("screen"));
        assert!(err.contains("overlay"));
        assert!(err.contains("color_burn"));
    }
}

mod compositor_request_vo {
    use psd_compositor::taxonomy_compositor_vo::{CompositorOperationVO, CompositorRequestVO};

    #[test]
    fn debug_includes_shared_scene_and_frame_index() {
        let vo = CompositorRequestVO {
            operation: CompositorOperationVO::IterFrames,
            psd_path: None,
            work_dir: None,
            scene: None,
            shared_scene: None,
            frame_index: Some(42),
            background: None,
            effectcraft_transport: None,
            progress_callback: None,
        };
        let dbg = format!("{vo:?}");
        assert!(
            dbg.contains("shared_scene"),
            "shared_scene missing from Debug: {dbg}"
        );
        assert!(
            dbg.contains("frame_index"),
            "frame_index missing from Debug: {dbg}"
        );
    }
}

mod compositor_scene_vo {
    use psd_compositor::taxonomy_compositor_scene_vo::{CameraState, SceneFrame, SceneLayer};

    #[test]
    fn scene_frame_rejects_zero_output_size() {
        let err = SceneFrame::new(vec![], CameraState::default(), (0, 100), 0).unwrap_err();
        assert!(err.to_string().contains("output size must be positive"));
    }

    #[test]
    fn scene_frame_rejects_negative_output_size() {
        // f32 of u32 can't be negative, but the path is still covered by the zero case.
        let err = SceneFrame::new(vec![], CameraState::default(), (0, 0), 0).unwrap_err();
        assert!(err.to_string().contains("output size must be positive"));
    }

    #[test]
    fn composited_scene_validate_rejects_zero_size() {
        let bg = SceneLayer::new(
            "bg",
            "bg",
            psd_compositor::taxonomy_compositor_scene_vo::SceneLayerKind::Design,
            "",
        )
        .expect("bg");
        let canvas = SceneLayer::new(
            "canvas",
            "canvas",
            psd_compositor::taxonomy_compositor_scene_vo::SceneLayerKind::Canvas,
            "",
        )
        .expect("canvas");
        let vo = psd_compositor::taxonomy_compositor_vo::CompositedSceneVO {
            source_path: Default::default(),
            work_dir: Default::default(),
            ecproj_path: Default::default(),
            scripting_manifest_path: Default::default(),
            total_frames: 10,
            fps: 30.0,
            output_size: (0, 100),
            doc_canvas_rect: psd_compositor::taxonomy_compositor_vo::CanvasRect::new(
                0.0, 0.0, 100.0, 100.0,
            ),
            scene_tex_dir: Default::default(),
            manifest_layers: vec![],
            animator_layers: Default::default(),
            layer_images: Default::default(),
            canvas_size: (0, 100),
            scene_origin: (0, 0),
            design_mockup_layers: vec![],
            background_plane: bg,
            canvas_plane: canvas,
            runtime_document_rect: (0, 0, 0, 0),
            screen_transform: psd_animator::ScreenSpaceTransform::from_source_bounds(
                (0.0, 0.0, 100.0, 100.0),
                (0.0, 0.0, 100.0, 100.0),
                1.0,
            )
            .expect("transform"),
            camera_distance: 1.0,
            scene_fit_scale: 1.0,
            ui_scale: 1.0,
        };
        assert!(vo.validate().is_err());
    }

    #[test]
    fn composited_scene_validate_accepts_positive_size() {
        let bg = SceneLayer::new(
            "bg",
            "bg",
            psd_compositor::taxonomy_compositor_scene_vo::SceneLayerKind::Design,
            "",
        )
        .expect("bg");
        let canvas = SceneLayer::new(
            "canvas",
            "canvas",
            psd_compositor::taxonomy_compositor_scene_vo::SceneLayerKind::Canvas,
            "",
        )
        .expect("canvas");
        let vo = psd_compositor::taxonomy_compositor_vo::CompositedSceneVO {
            source_path: Default::default(),
            work_dir: Default::default(),
            ecproj_path: Default::default(),
            scripting_manifest_path: Default::default(),
            total_frames: 10,
            fps: 30.0,
            output_size: (100, 100),
            doc_canvas_rect: psd_compositor::taxonomy_compositor_vo::CanvasRect::new(
                0.0, 0.0, 100.0, 100.0,
            ),
            scene_tex_dir: Default::default(),
            manifest_layers: vec![],
            animator_layers: Default::default(),
            layer_images: Default::default(),
            canvas_size: (100, 100),
            scene_origin: (0, 0),
            design_mockup_layers: vec![],
            background_plane: bg,
            canvas_plane: canvas,
            runtime_document_rect: (0, 0, 0, 0),
            screen_transform: psd_animator::ScreenSpaceTransform::from_source_bounds(
                (0.0, 0.0, 100.0, 100.0),
                (0.0, 0.0, 100.0, 100.0),
                1.0,
            )
            .expect("transform"),
            camera_distance: 1.0,
            scene_fit_scale: 1.0,
            ui_scale: 1.0,
        };
        assert!(vo.validate().is_ok());
    }
}

// --- End of previously-applied dead-API test removal ---
