//! Unit tests for `psd-compositor` utility modules (extracted from `src/utility_*.rs`).

mod texture_registry {
    use image::RgbaImage;
    use psd_compositor::utility_texture_registry::{
        new_texture_store, peek_texture, store_texture,
    };

    #[test]
    fn texture_round_trips_through_registry() {
        let mut store = new_texture_store();
        let image = RgbaImage::from_fn(4, 4, |_, _| image::Rgba([255, 0, 0, 255]));
        store_texture(&mut store, "test-texture.png", &image);
        let peeked = peek_texture(&mut store, "test-texture.png").expect("stored texture");
        assert_eq!(peeked.dimensions(), (4, 4));
    }

    #[test]
    fn missing_texture_returns_none() {
        let mut store = new_texture_store();
        assert!(peek_texture(&mut store, "no-such-texture.png").is_none());
    }
}

mod psd_loader {
    use std::collections::HashMap;

    use image::RgbaImage;
    use psd_compositor::taxonomy_compositor_vo::RootLayerRecord;
    use psd_compositor::utility_psd_loader::write_fx_clip_sidecar;
    use psd_shared::taxonomy_common_vo::sanitize_name;

    #[test]
    fn sanitize_name_strips_control_chars() {
        assert_eq!(sanitize_name("a\tb\0c"), "abc");
    }

    #[test]
    fn fx_clip_sidecar_writes_mask() {
        let layer = RootLayerRecord {
            layer_id: "layer_0".to_owned(),
            bbox: (0, 0, 100, 100),
            image: RgbaImage::new(100, 100),
            is_visible: true,
            display_name: "bg".to_owned(),
        };
        let mut layer_images = HashMap::new();
        layer_images.insert("layer_0".to_owned(), ((0, 0, 100, 100), layer));
        let dir = tempfile::tempdir().unwrap();
        let path = dir.path().join("fx-clip.png");
        write_fx_clip_sidecar(&path, (10, 10, 90, 90), &layer_images).unwrap();
        assert!(path.exists());
    }
}

mod manifest_ui {
    use image::RgbaImage;
    use psd_compositor::taxonomy_compositor_constant::BRUSH_MIN_RADIUS;
    use psd_compositor::utility_manifest_ui::{
        brush_cursor_position, brush_cursor_radius, draw_brush_ring, manifest_brush_size,
    };

    #[test]
    fn brush_cursor_radius_never_below_minimum() {
        assert_eq!(brush_cursor_radius((1, 1), 2.0), BRUSH_MIN_RADIUS);
    }

    #[test]
    fn brush_cursor_position_left_starts_at_origin_center() {
        let (x, y) = brush_cursor_position((10, 20), (100, 50), 0.0, "left", "horizontal");
        assert_eq!(x, 10.0);
        assert_eq!(y, 45.0);
    }

    #[test]
    fn brush_cursor_position_top_moves_down() {
        let (x, y) = brush_cursor_position((0, 0), (100, 50), 0.5, "top", "vertical");
        assert_eq!(x, 50.0);
        assert_eq!(y, 25.0);
    }

    #[test]
    fn manifest_brush_size_defaults_without_keyframes() {
        let layer = serde_json::json!({});
        assert_eq!(manifest_brush_size(&layer, 0), 10.0);
    }

    #[test]
    fn draw_brush_ring_stays_in_bounds() {
        let mut canvas = RgbaImage::new(50, 50);
        draw_brush_ring(&mut canvas, (25.0, 25.0), 5.0, [255, 0, 0, 255]);
        assert!(canvas.pixels().any(|p| p[3] > 0));
    }
}

mod brush_reveal {
    use image::RgbaImage;
    use psd_compositor::taxonomy_compositor_cache_vo::SilhouetteAlphaCache;
    use psd_compositor::utility_brush_reveal::{
        apply_brush_reveal, clip_brush_to_silhouette, manifest_clip_progress,
    };

    fn solid(width: u32, height: u32) -> RgbaImage {
        RgbaImage::from_fn(width, height, |_, _| image::Rgba([200, 100, 50, 255]))
    }

    #[test]
    fn brush_reveal_zero_progress_hides_layer() {
        let image = solid(10, 10);
        let out = apply_brush_reveal(&image, 0.0, "top", 16.0, None);
        assert_eq!(out.get_pixel(0, 0)[3], 0);
    }

    #[test]
    fn brush_reveal_full_progress_keeps_alpha() {
        let image = solid(10, 10);
        let out = apply_brush_reveal(&image, 1.0, "top", 16.0, None);
        assert_eq!(out.get_pixel(5, 5)[3], 255);
    }

    #[test]
    fn brush_reveal_half_progress_reveals_upper_half() {
        let image = solid(10, 10);
        let out = apply_brush_reveal(&image, 0.5, "top", 1.0, None);
        assert_eq!(out.get_pixel(5, 0)[3], 255);
        assert_eq!(out.get_pixel(5, 9)[3], 0);
    }

    #[test]
    fn clip_progress_zero_passes_through() {
        let image = solid(10, 10);
        let mut cache = SilhouetteAlphaCache::new();
        let sil = solid(10, 10);
        let out = clip_brush_to_silhouette(
            &image,
            (0, 0),
            Some(((0, 0, 10, 10), &sil)),
            0.0,
            "top",
            &mut cache,
        );
        assert_eq!(out.get_pixel(0, 0), image.get_pixel(0, 0));
    }

    #[test]
    fn manifest_clip_progress_full_after_end() {
        let layer = serde_json::json!({
            "visible_range": [0, 30],
            "clip_duration": 1.0
        });
        assert_eq!(manifest_clip_progress(&layer, 30, 30.0), 1.0);
        assert_eq!(manifest_clip_progress(&layer, 0, 30.0), 0.0);
    }
}

mod scene_planes {
    use psd_compositor::taxonomy_compositor_constant::{CANVAS_COLOR, PANEL_COLOR};
    use psd_compositor::utility_scene_planes::{
        build_document_canvas_plane, build_workspace_background_plane, resolve_background_color,
    };
    use tempfile::tempdir;

    #[test]
    fn workspace_background_has_correct_depth() {
        let dir = tempdir().unwrap();
        let layer = build_workspace_background_plane(dir.path(), (100, 100), PANEL_COLOR);
        assert_eq!(layer.transform.position.z, -200.0);
        assert_eq!(layer.transform.scale.x, 1.0);
    }

    #[test]
    fn document_canvas_has_correct_depth_and_scale() {
        let dir = tempdir().unwrap();
        let layer = build_document_canvas_plane(dir.path(), (100, 100), 0.5, CANVAS_COLOR);
        assert_eq!(layer.transform.position.z, -100.0);
        assert_eq!(layer.transform.scale.x, 0.5);
    }

    #[test]
    fn resolve_background_color_falls_back_to_panel() {
        assert_eq!(resolve_background_color(Some("unknown")), PANEL_COLOR);
        assert_eq!(resolve_background_color(None), PANEL_COLOR);
    }
}

mod photoshop_layers {
    use psd_compositor::utility_photoshop_layers::{
        LAYER_ROW_HEIGHT, build_layer_row, layer_row_rects, render_layer_row,
    };

    #[test]
    fn layer_rows_stack_downwards() {
        let rects = layer_row_rects((10.0, 0.0, 200.0, 300.0), 20.0, 3);
        assert_eq!(rects.len(), 3);
        assert_eq!(rects[0].1, 20.0);
        assert_eq!(rects[1].1, 20.0 + LAYER_ROW_HEIGHT);
    }

    #[test]
    fn render_layer_row_paints_swatch() {
        let row = build_layer_row(
            (0.0, 0.0, 200.0, 28.0),
            0.0,
            "Layer 1".to_owned(),
            [200, 50, 50, 255],
            true,
        );
        let image = render_layer_row(&row);
        assert_eq!(image.dimensions(), (200, 28));
        // The swatch area at the left is painted with the row swatch.
        assert_eq!(image.get_pixel(8, 14), &image::Rgba([200, 50, 50, 255]));
    }
}

mod photoshop_geometry {
    use psd_compositor::utility_photoshop_geometry::{
        document_export_rect, inset_rect, rect_intersection, rect_union,
    };

    #[test]
    fn rect_union_takes_outer_edges() {
        assert_eq!(
            rect_union((0.0, 0.0, 10.0, 10.0), (5.0, 5.0, 20.0, 20.0)),
            (0.0, 0.0, 20.0, 20.0)
        );
    }

    #[test]
    fn rect_intersection_clamps_to_overlap() {
        assert_eq!(
            rect_intersection((0.0, 0.0, 10.0, 10.0), (5.0, 5.0, 20.0, 20.0)),
            (5.0, 5.0, 10.0, 10.0)
        );
    }

    #[test]
    fn inset_rect_degenerates_safely() {
        let r = inset_rect((0.0, 0.0, 10.0, 10.0), 100.0);
        assert!(r.2 >= r.0 && r.3 >= r.1);
    }

    #[test]
    fn document_export_rect_stays_inside_viewport() {
        let r = document_export_rect((0.0, 0.0, 100.0, 100.0), (10.0, 10.0, 90.0, 90.0), 1.5);
        assert!(r.0 >= 0.0 && r.2 <= 100.0 && r.1 >= 0.0 && r.3 <= 100.0);
    }
}

mod photoshop_chrome {
    use psd_compositor::utility_photoshop_chrome::{
        CHROME_PANEL_WIDTH, CHROME_TOOLBAR_WIDTH, build_photoshop_chrome_planes, chrome_layout,
    };

    #[test]
    fn chrome_layout_carves_viewport_interior() {
        let layout = chrome_layout((1080, 1920));
        assert!(layout.document_viewport.0 >= CHROME_TOOLBAR_WIDTH);
        assert!(layout.document_viewport.2 <= 1080.0 - CHROME_PANEL_WIDTH);
    }

    #[test]
    fn chrome_planes_have_rasters() {
        let planes = build_photoshop_chrome_planes((540, 960));
        assert_eq!(planes.len(), 4);
        for plane in &planes {
            assert!(plane.pixels_ref().is_some());
        }
    }
}

mod software_rasterizer {
    use image::{ImageBuffer, Rgba};
    use psd_compositor::taxonomy_compositor_scene_vo::{
        CameraState, Scale3, SceneFrame, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
    };
    use psd_compositor::taxonomy_compositor_vo::InteractionSpriteVO;
    use psd_compositor::utility_software_rasterizer::{
        apply_mask_and_opacity, composite_interaction_sprites, render_scene_software,
        resolve_layer_pixels,
    };

    #[test]
    fn apply_mask_and_opacity_resizes_mismatched_mask_and_scales_alpha() {
        let dir = tempfile::tempdir().expect("tempdir");
        let mask_path = dir.path().join("mask.png");
        let mask_img = image::GrayImage::from_pixel(2, 2, image::Luma([128]));
        mask_img.save(&mask_path).expect("save mask");

        let mut layer = SceneLayer::new("masked", "Masked", SceneLayerKind::Design, String::new())
            .expect("layer");
        layer.mask_texture_path = Some(mask_path.to_string_lossy().into_owned());
        layer.opacity = 0.5;

        let mut img = ImageBuffer::from_pixel(4, 4, Rgba([200, 100, 50, 255]));
        apply_mask_and_opacity(&mut img, &layer);
        // min(255, 128) = 128, then * 0.5 = 64.
        assert_eq!(img.get_pixel(0, 0)[3], 64);

        // Missing/corrupt mask falls back gracefully to opacity-only scaling.
        let missing_mask = dir.path().join("missing-mask.png");
        layer.mask_texture_path = Some(missing_mask.to_string_lossy().into_owned());
        let mut img2 = ImageBuffer::from_pixel(4, 4, Rgba([200, 100, 50, 200]));
        apply_mask_and_opacity(&mut img2, &layer);
        assert_eq!(img2.get_pixel(0, 0)[3], 100);
    }

    #[test]
    fn resolve_layer_pixels_loads_from_path_or_falls_back_to_blank() {
        let dir = tempfile::tempdir().expect("tempdir");
        let tex_path = dir.path().join("layer.png");
        ImageBuffer::from_pixel(3, 3, Rgba([10u8, 20, 30, 255]))
            .save(&tex_path)
            .expect("save texture");

        let loaded_layer = SceneLayer::new(
            "disk",
            "Disk",
            SceneLayerKind::Design,
            tex_path.to_string_lossy(),
        )
        .expect("layer");
        let loaded = resolve_layer_pixels(&loaded_layer);
        assert_eq!(loaded.dimensions(), (3, 3));
        assert_eq!(loaded.get_pixel(1, 1), &Rgba([10, 20, 30, 255]));

        let missing_layer = SceneLayer::new(
            "missing",
            "Missing",
            SceneLayerKind::Design,
            dir.path().join("nope.png").to_string_lossy(),
        )
        .expect("layer");
        let fallback = resolve_layer_pixels(&missing_layer);
        assert_eq!(fallback.dimensions(), (1, 1));
        assert_eq!(fallback.get_pixel(0, 0), &Rgba([0, 0, 0, 0]));
    }

    #[test]
    fn render_scene_software_skips_hidden_and_blends_nonnormal_without_double_composite() {
        let mut base =
            SceneLayer::new("base", "Base", SceneLayerKind::Canvas, String::new()).expect("base");
        base.transform = SceneTransform::new(
            Vector3::new(0.0, 0.0, -10.0),
            Default::default(),
            Scale3::new(1.0, 1.0, 1.0),
        );
        base.image_data = Some(ImageBuffer::from_pixel(32, 32, Rgba([200, 200, 200, 128])));

        let mut hidden = SceneLayer::new("hidden", "Hidden", SceneLayerKind::Design, String::new())
            .expect("hidden");
        hidden.visible = false;
        hidden.image_data = Some(ImageBuffer::from_pixel(32, 32, Rgba([255, 0, 0, 255])));

        let mut multiply =
            SceneLayer::new("mult", "Mult", SceneLayerKind::Design, String::new()).expect("mult");
        multiply.blend_mode = "multiply".to_owned();
        multiply.image_data = Some(ImageBuffer::from_pixel(32, 32, Rgba([128, 128, 128, 255])));

        let frame = SceneFrame::new(
            vec![base, hidden, multiply],
            CameraState::canonical(),
            (32, 32),
            0,
        )
        .expect("frame");
        let out = render_scene_software(&frame, None);
        let center = out.get_pixel(16, 16);
        // Hidden red layer must not appear; center must be non-transparent and darkened by multiply.
        assert!(center[3] > 0);
        assert!(center[0] < 200);
    }

    #[test]
    fn composite_interaction_sprites_clips_negative_offsets_without_snapping() {
        let mut canvas = ImageBuffer::from_pixel(16, 16, Rgba([0, 0, 0, 255]));
        let cursor = ImageBuffer::from_pixel(6, 6, Rgba([255, 0, 0, 255]));
        let sprites = InteractionSpriteVO {
            cursor_image: Some(cursor),
            cursor_position: (0.0, 0.0),
            brush_image: None,
            brush_position: (0.0, 0.0),
            brush_radius: 4.0,
        };
        composite_interaction_sprites(&mut canvas, &sprites);
        // Centered at (0, 0) with 6x6 => covers [-3, 3), so (0..3, 0..3) is red and (4, 4) stays black.
        assert_eq!(canvas.get_pixel(0, 0), &Rgba([255, 0, 0, 255]));
        assert_eq!(canvas.get_pixel(4, 4), &Rgba([0, 0, 0, 255]));
    }
}
