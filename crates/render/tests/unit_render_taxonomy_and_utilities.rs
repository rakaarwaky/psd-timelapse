//! Unit tests for Render taxonomy VOs, WGSL shader specs, motion blur, and encode args.

use std::path::Path;

use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use psd_render::{
    AspectRatio, BlendDispatchMode, EncodingConfig, FboAccumStateVO, FrameBufferBytesVO,
    PboRingBufferVO, PboSlotState, RecordingParams, RenderDeviceConfigVO, SurfaceHandleVO,
    accum_shader_spec, accumulate_linear_light, blend_dispatch_mode, build_ffmpeg_command_args,
    centered_shutter_samples, create_accum_fbo_spec, interpolate_scene_frame,
    normalize_video_dimensions, quad_shader_spec, resolve_encoding_config, resolve_shader_spec,
    shutter_sample_pairs, validate_shader_spec,
};
use psd_shared::taxonomy_common_vo::{BlendMode, FilePath};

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
    assert_eq!(weights.len(), 3);

    let interp = interpolate_scene_frame(&f0, &f1, 0.5);
    assert!((interp.layers[0].transform.position.x - 50.0).abs() < 1e-4);

    let pairs = shutter_sample_pairs(Some(&f0), &f1, Some(&f2), 3).expect("3-sample pairs");
    assert_eq!(pairs.len(), 3);

    let s0 = vec![0u8; 4 * 4 * 4];
    let s1 = vec![255u8; 4 * 4 * 4];
    let acc = accumulate_linear_light(&[&s0, &s1], &[0.5, 0.5], 4, 4).expect("accumulate");
    assert_eq!(acc.len(), 64);
    assert!(acc[0] > 128);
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
fn unit_pbo_fbo_and_blend_helpers() {
    let mut ring = PboRingBufferVO::new(8, 8);
    assert_eq!(ring.frame_bytes(), 256);
    assert_eq!(ring.advance(), 0);
    assert_eq!(ring.slots[0], PboSlotState::InFlight);
    ring.disable();
    assert!(!ring.enabled);

    let spec = create_accum_fbo_spec(16, 16);
    assert_eq!(spec.sample_fbo.width, 16);
    let mut accum = FboAccumStateVO::new(16, 16);
    assert_eq!(accum.active_index, 0);
    accum.flip();
    assert_eq!(accum.active_index, 1);

    assert_eq!(
        blend_dispatch_mode(BlendMode::Normal),
        BlendDispatchMode::Normal
    );
    assert_eq!(
        blend_dispatch_mode(BlendMode::Multiply),
        BlendDispatchMode::HardwareFactors
    );
    assert_eq!(
        blend_dispatch_mode(BlendMode::Overlay),
        BlendDispatchMode::NonNormalComposite
    );
}
