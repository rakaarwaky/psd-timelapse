//! Dogfood tests for headless `craft-gpu-null`, PNG sequence output, and cancellation cleanup.

use craft_gpu::{GpuContext, WorkerKind};
use craft_gpu_null::NullContext;
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind,
};
use psd_render::{
    CapabilitiesVideoEncoder, IVideoEncoderProtocol, RecordingParams, RenderContainer,
    RendererOperationVO, RendererRequestVO,
};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config;

#[test]
fn dogfood_gpu_null_context_buffer_roundtrip() {
    let mut ctx = NullContext::new(WorkerKind::Main);
    assert_eq!(ctx.caps().backend_name, "null");
    let handle = ctx.upload_buffer("frame", &[1, 2, 3, 4]).expect("upload");
    let bytes = ctx.read_buffer(handle).expect("read");
    assert_eq!(bytes, vec![1, 2, 3, 4]);
    ctx.free_buffer(handle);
}

#[test]
fn dogfood_png_sequence_output_and_cancel_cleanup() {
    let dir = tempfile::tempdir().expect("tempdir");
    let seq_dir = dir.path().join("frames");

    let mut layer = SceneLayer::new("bg", "BG", SceneLayerKind::Canvas, "").expect("bg");
    layer.image_data = Some(image::RgbaImage::from_pixel(
        16,
        16,
        image::Rgba([10, 200, 30, 255]),
    ));
    let frames = vec![
        SceneFrame {
            layers: vec![layer.clone()],
            camera: CameraState::default(),
            output_size: (32, 32),
            frame_index: 0,
        },
        SceneFrame {
            layers: vec![layer],
            camera: CameraState::default(),
            output_size: (32, 32),
            frame_index: 1,
        },
    ];

    let cfg = PsdToMp4Config {
        width: 32,
        height: 32,
        png_sequence: true,
        ..Default::default()
    };

    let container = RenderContainer::new("ffmpeg", Some("cpu"));
    let resp = container
        .aggregate()
        .execute(RendererRequestVO {
            operation: RendererOperationVO::RenderVideo,
            frames: Some(frames),
            total_frames: 2,
            fps: 30.0,
            output_path: Some(seq_dir.clone()),
            config: Some(cfg),
            progress_callback: None,
        })
        .expect("PNG sequence render should succeed");
    assert!(resp.result.expect("result").png_sequence);
    assert!(seq_dir.join("frame_000001.png").is_file());
    assert!(seq_dir.join("frame_000002.png").is_file());

    let cancel_mp4 = dir.path().join("cancelled.mp4");
    let encoder = CapabilitiesVideoEncoder::default();
    let params = RecordingParams::new(
        FilePath::new(cancel_mp4.display().to_string()),
        (32, 32),
        30.0,
    );
    encoder.start_recording(&params).expect("start");
    encoder.cancel();
    assert!(!cancel_mp4.exists());
    assert_eq!(encoder.frame_count().value, 0);
}
