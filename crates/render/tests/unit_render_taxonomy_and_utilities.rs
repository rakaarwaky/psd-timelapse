//! Unit tests for Render taxonomy VOs, WGSL shader specs, motion blur, blend, and validation.

use std::path::Path;
use std::sync::Arc;

use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use psd_render::{
    AspectRatio, CapabilitiesFrameRasterizer, CapabilitiesVideoEncoder, EncodingConfig,
    FrameBufferBytesVO, IFrameRasterizerProtocol, IRendererProtocol, IVideoEncoderProtocol,
    RecordingParams, RenderContainer, RenderDeviceConfigVO, RendererError, RendererOperationVO,
    RendererRequestVO, SurfaceHandleVO, accum_shader_spec, accumulate_rgba_linear_light,
    build_ffmpeg_command_args, centered_shutter_samples, composite_layer_rgba,
    image_content_digest, interpolate_scene_frame, normalize_video_dimensions, parse_blend_mode,
    prepare_output_file, prepare_output_sequence, quad_shader_spec, render_frame_gpu,
    resolve_encoding_config, resolve_shader_spec, validate_shader_spec,
};
use psd_shared::taxonomy_common_vo::{BlendMode, FilePath};
use psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config;

fn sample_frame(frame_index: u32, x: f32) -> SceneFrame {
    let mut layer = SceneLayer::new("l1", "Layer 1", SceneLayerKind::Design, "").expect("layer");
    layer.transform = SceneTransform {
        position: Vector3::new(x, 0.0, 0.0),
        ..Default::default()
    };
    layer.image_data = Some(image::RgbaImage::from_pixel(
        4,
        4,
        image::Rgba([200, 100, 50, 255]),
    ));
    SceneFrame {
        layers: vec![layer],
        camera: CameraState::default(),
        output_size: (1080, 1920),
        frame_index,
    }
}

#[test]
fn unit_value_object_validation() {
    assert!(RenderDeviceConfigVO::new(0, 100).is_err());
    assert!(RenderDeviceConfigVO::new(100, 0).is_err());
    assert!(RenderDeviceConfigVO::new(1080, 1920).is_ok());

    assert!(SurfaceHandleVO::new("  ", 10, 10, false).is_err());
    assert!(SurfaceHandleVO::new("k", 0, 10, false).is_err());
    assert!(SurfaceHandleVO::new("k", 10, 10, true).is_ok());

    assert!(AspectRatio::new(" ").is_err());
    assert!(FrameBufferBytesVO::new(vec![0; 10], 2, 2, 0).is_err());
    assert!(FrameBufferBytesVO::new(vec![0; 16], 2, 2, 0).is_ok());
}

#[test]
fn unit_wgsl_shaders_validate_cleanly() {
    assert!(validate_shader_spec(&quad_shader_spec()).is_ok());
    assert!(validate_shader_spec(&accum_shader_spec()).is_ok());
    assert!(validate_shader_spec(&resolve_shader_spec()).is_ok());
}

#[test]
fn unit_motion_blur_shutter_and_linear_accumulation() {
    let f0 = sample_frame(0, 0.0);
    let f1 = sample_frame(1, 100.0);
    let f2 = sample_frame(2, 200.0);

    let (samples, weights) = centered_shutter_samples(Some(&f0), &f1, Some(&f2));
    assert_eq!(samples.len(), 3);
    assert_eq!(weights, vec![0.15, 0.70, 0.15]);

    // Missing neighbors -> 1-sample bypass.
    let (s_no_prev, w_no_prev) = centered_shutter_samples(None, &f1, Some(&f2));
    assert_eq!(s_no_prev.len(), 1);
    assert_eq!(w_no_prev, vec![1.0]);

    // Output size mismatch -> 1-sample bypass.
    let mut f2_mismatch = f2.clone();
    f2_mismatch.output_size = (720, 1280);
    let (s_mismatch, _) = centered_shutter_samples(Some(&f0), &f1, Some(&f2_mismatch));
    assert_eq!(s_mismatch.len(), 1);

    // Visibility discontinuity -> 1-sample bypass.
    let mut f2_hidden = f2.clone();
    f2_hidden.layers[0].visible = false;
    let (s_vis, _) = centered_shutter_samples(Some(&f0), &f1, Some(&f2_hidden));
    assert_eq!(s_vis.len(), 1);

    // Keyframe velocity boundary (prev->curr = 2, curr->next = 100) -> 1-sample bypass.
    let f0_boundary = sample_frame(0, 98.0);
    let (s_boundary, _) = centered_shutter_samples(Some(&f0_boundary), &f1, Some(&f2));
    assert_eq!(s_boundary.len(), 1);

    // Low velocity (< 0.5 px) -> 1-sample bypass.
    let f0_slow = sample_frame(0, 99.9);
    let f2_slow = sample_frame(2, 100.1);
    let (s_slow, _) = centered_shutter_samples(Some(&f0_slow), &f1, Some(&f2_slow));
    assert_eq!(s_slow.len(), 1);

    let interp = interpolate_scene_frame(&f0, &f1, 0.5);
    assert!((interp.layers[0].transform.position.x - 50.0).abs() < 1e-4);

    let s0 = vec![0u8; 4 * 4 * 4];
    let s1 = vec![255u8; 4 * 4 * 4];
    let acc = accumulate_rgba_linear_light(&[&s0, &s1], &[0.5, 0.5], 4, 4).expect("accumulate");
    assert_eq!(acc.len(), 64);
    assert!(acc[0] > 128);

    // Accumulation error paths.
    assert!(matches!(
        accumulate_rgba_linear_light(&[], &[], 4, 4),
        Err(RendererError::Rasterization(_))
    ));
    assert!(matches!(
        accumulate_rgba_linear_light(&[&s0], &[0.5, 0.5], 4, 4),
        Err(RendererError::Rasterization(_))
    ));
    assert!(matches!(
        accumulate_rgba_linear_light(&[&[0u8; 8]], &[1.0], 4, 4),
        Err(RendererError::Rasterization(_))
    ));
    assert!(matches!(
        accumulate_rgba_linear_light(&[&s0], &[0.0], 4, 4),
        Err(RendererError::Rasterization(_))
    ));
}

#[test]
fn unit_encode_args_and_dimensions() {
    assert_eq!(normalize_video_dimensions((1081, 1921)), (1082, 1922));
    assert_eq!(normalize_video_dimensions((0, 0)), (2, 2));

    let cfg = resolve_encoding_config("libx264", None, None, None);
    assert_eq!(cfg, EncodingConfig::default());

    let rec = RecordingParams::new(FilePath::new("out.mp4"), (1080, 1920), 30.0);
    let args = build_ffmpeg_command_args("ffmpeg", Path::new("out.mp4"), (1080, 1920), &rec, &cfg);
    assert!(args.contains(&"-movflags".to_owned()));
    assert!(args.contains(&"+faststart".to_owned()));
    assert!(args.contains(&"9:16".to_owned()));
}

#[test]
fn unit_blend_mode_parsing_and_compositing() {
    assert_eq!(parse_blend_mode("  Multiply "), BlendMode::Multiply);
    assert_eq!(parse_blend_mode("HARD LIGHT"), BlendMode::HardLight);
    assert_eq!(parse_blend_mode("unknown_mode"), BlendMode::Normal);

    // Normal blend: transparent source leaves dst unchanged; opaque replaces; both zero stays zero.
    let mut canvas = image::RgbaImage::from_pixel(2, 2, image::Rgba([0, 0, 0, 0]));
    canvas.put_pixel(1, 0, image::Rgba([100, 150, 200, 255]));
    let mut layer = image::RgbaImage::from_pixel(2, 2, image::Rgba([0, 0, 0, 0]));
    layer.put_pixel(0, 1, image::Rgba([200, 50, 10, 255]));
    composite_layer_rgba(&mut canvas, &layer, "normal");
    assert_eq!(*canvas.get_pixel(0, 0), image::Rgba([0, 0, 0, 0]));
    assert_eq!(*canvas.get_pixel(1, 0), image::Rgba([100, 150, 200, 255]));
    assert_eq!(*canvas.get_pixel(0, 1), image::Rgba([200, 50, 10, 255]));

    // Non-normal Multiply with mismatched dimensions.
    let mut wide_canvas = image::RgbaImage::from_pixel(4, 4, image::Rgba([200, 200, 200, 255]));
    let small_layer = image::RgbaImage::from_pixel(2, 2, image::Rgba([128, 255, 0, 255]));
    composite_layer_rgba(&mut wide_canvas, &small_layer, "multiply");
    assert!(wide_canvas.get_pixel(0, 0)[0] < 120);
    assert_eq!(
        *wide_canvas.get_pixel(3, 3),
        image::Rgba([200, 200, 200, 255])
    );
}

#[test]
fn unit_zero_sized_image_and_digest_uniqueness() {
    let mut zero_layer =
        SceneLayer::new("empty", "Empty", SceneLayerKind::Design, "").expect("layer");
    zero_layer.image_data = Some(image::RgbaImage::new(0, 0));
    let frame = SceneFrame {
        layers: vec![zero_layer],
        camera: CameraState::default(),
        output_size: (16, 16),
        frame_index: 0,
    };
    let out = render_frame_gpu(&frame, None).expect("0x0 layer should not panic");
    assert_eq!(out.dimensions(), (16, 16));

    let img_a = image::RgbaImage::from_pixel(4, 4, image::Rgba([1, 2, 3, 255]));
    let d_a = image_content_digest(&img_a);
    drop(img_a);
    let img_b = image::RgbaImage::from_pixel(4, 4, image::Rgba([4, 5, 6, 255]));
    let d_b = image_content_digest(&img_b);
    assert_ne!(d_a, d_b);
}

#[test]
fn unit_encoder_and_runner_validation_and_error_paths() {
    let dir = tempfile::tempdir().expect("tempdir");
    let encoder = CapabilitiesVideoEncoder::default();

    // Operations without active recording.
    assert!(matches!(
        encoder.add_frame(&[0u8; 64]),
        Err(RendererError::VideoEncoding(_))
    ));
    assert!(matches!(
        encoder.save(),
        Err(RendererError::VideoEncoding(_))
    ));

    // Unsupported codec in rust-h264 mode.
    let mut bad_codec = RecordingParams::new(
        FilePath::new(dir.path().join("bad_codec.mp4").display().to_string()),
        (32, 32),
        30.0,
    );
    bad_codec.codec = "libx265".to_owned();
    assert!(matches!(
        encoder.start_recording(&bad_codec),
        Err(RendererError::CodecSelection(_))
    ));

    // Callback querying encoder state does not deadlock, plus double start & byte-len mismatch.
    let enc_arc = Arc::new(CapabilitiesVideoEncoder::default());
    let enc_cb = enc_arc.clone();
    let mut ok_params = RecordingParams::new(
        FilePath::new(dir.path().join("cb.mp4").display().to_string()),
        (32, 32),
        30.0,
    );
    ok_params.progress_callback = Some(Arc::new(move |_ev| {
        let _ = enc_cb.frame_count();
        let _ = enc_cb.get_progress();
    }));
    enc_arc
        .start_recording(&ok_params)
        .expect("start_recording");
    assert!(matches!(
        enc_arc.start_recording(&ok_params),
        Err(RendererError::VideoEncoding(_))
    ));
    assert!(matches!(
        enc_arc.add_frame(&[0u8; 16]),
        Err(RendererError::VideoEncoding(_))
    ));
    enc_arc.cancel();

    // Symlink output guards on Unix.
    #[cfg(unix)]
    {
        let target = dir.path().join("target.mp4");
        std::fs::write(&target, b"x").expect("write target");
        let sym_file = dir.path().join("sym.mp4");
        std::os::unix::fs::symlink(&target, &sym_file).expect("symlink file");
        assert!(matches!(
            prepare_output_file(&sym_file),
            Err(RendererError::VideoEncoding(_))
        ));
        let sym_dir = dir.path().join("sym_dir");
        std::os::unix::fs::symlink(dir.path(), &sym_dir).expect("symlink dir");
        assert!(matches!(
            prepare_output_sequence(&sym_dir),
            Err(RendererError::VideoEncoding(_))
        ));
    }

    // Orchestrator & runner validation paths.
    let container = RenderContainer::new("ffmpeg", Some("cpu"));
    let agg = container.aggregate();

    assert!(matches!(
        agg.execute(RendererRequestVO::default()),
        Err(RendererError::Validation(_))
    ));
    assert!(matches!(
        agg.execute(RendererRequestVO {
            operation: RendererOperationVO::RenderVideo,
            frames: Some(Vec::new()),
            output_path: Some(dir.path().join("empty.mp4")),
            ..Default::default()
        }),
        Err(RendererError::Validation(_))
    ));

    let f32x32 = SceneFrame {
        layers: Vec::new(),
        camera: CameraState::default(),
        output_size: (32, 32),
        frame_index: 0,
    };

    // fps < 1.0 and NaN.
    for bad_fps in [0.5f32, f32::NAN] {
        let mut req =
            RendererRequestVO::render_video(vec![f32x32.clone()], dir.path().join("bad_fps.mp4"));
        req.fps = bad_fps;
        assert!(matches!(
            agg.execute(req),
            Err(RendererError::Validation(_))
        ));
    }

    // Short frame stream (declared 3, provided 1).
    let mut short_req =
        RendererRequestVO::render_video(vec![f32x32.clone()], dir.path().join("short.mp4"));
    short_req.total_frames = 3;
    assert!(matches!(
        agg.execute(short_req),
        Err(RendererError::Validation(_))
    ));

    // config: None infers frame output_size (32x32) instead of failing against 1080x1920.
    let inferred_mp4 = dir.path().join("inferred.mp4");
    let inferred_req = RendererRequestVO::render_video(vec![f32x32.clone()], inferred_mp4.clone());
    let resp = agg.execute(inferred_req).expect("inferred size render");
    assert_eq!(resp.result.expect("result").total_frames, 1);
    assert!(inferred_mp4.is_file());

    // Odd-dimension config vs odd frame output_size fails cleanly before encoding.
    let odd_frame = SceneFrame {
        layers: Vec::new(),
        camera: CameraState::default(),
        output_size: (31, 31),
        frame_index: 0,
    };
    let mut odd_req = RendererRequestVO::render_video(vec![odd_frame], dir.path().join("odd.mp4"));
    odd_req.config = Some(PsdToMp4Config {
        width: 31,
        height: 31,
        ..Default::default()
    });
    assert!(matches!(
        agg.execute(odd_req),
        Err(RendererError::Validation(_))
    ));

    // Direct runner total_frames == 0 check.
    let runner = psd_render::CapabilitiesRendererRunner::new(
        container.render_context.clone(),
        container.surface_manager.clone(),
        Arc::new(CapabilitiesFrameRasterizer::default()),
        container.video_encoder.clone(),
    );
    let mut iter = std::iter::once(f32x32);
    assert!(matches!(
        runner.render_video(&mut iter, 0, 30.0, &dir.path().join("z.mp4"), None, None),
        Err(RendererError::Validation(_))
    ));
    let _ = CapabilitiesFrameRasterizer::default()
        .rasterize(&sample_frame(0, 0.0))
        .is_ok();
}
