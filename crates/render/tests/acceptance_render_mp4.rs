//! Acceptance test: end-to-end MP4 H.264 encode + faststart mux via `craft-video` & `craft-media`.

use std::fs::File;

use craft_media::isobmff::{TrackKind, open as open_mp4};
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use psd_render::{
    CapabilitiesVideoEncoder, IVideoEncoderProtocol, RecordingParams, RenderContainer,
    RendererOperationVO, RendererRequestVO,
};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config;

#[test]
fn acceptance_video_encoder_writes_valid_mp4_with_h264_track() {
    let dir = tempfile::tempdir().expect("tempdir");
    let mp4_path = dir.path().join("acceptance.mp4");

    let encoder = CapabilitiesVideoEncoder::default();
    let mut params = RecordingParams::new(
        FilePath::new(mp4_path.display().to_string()),
        (64, 64),
        30.0,
    );
    params.target_frames = Some(4);
    encoder.start_recording(&params).expect("start_recording");

    for i in 0..4u8 {
        let mut frame = vec![0u8; 64 * 64 * 4];
        for px in frame.as_chunks_mut::<4>().0 {
            px[0] = i.saturating_mul(60);
            px[1] = 120;
            px[2] = 200;
            px[3] = 255;
        }
        encoder.add_frame(&frame).expect("add_frame");
    }

    assert_eq!(encoder.frame_count().value, 4);
    let saved = encoder.save().expect("save");
    assert_eq!(saved.value, mp4_path.display().to_string());
    assert!(mp4_path.is_file());

    let file = File::open(&mp4_path).expect("open mp4");
    let mp4 = open_mp4(file).expect("parse mp4");
    let tracks = &mp4.tracks;
    assert_eq!(tracks.len(), 1);
    assert_eq!(tracks[0].kind, TrackKind::Video);
    assert_eq!(tracks[0].samples.len(), 4);
}

#[test]
fn acceptance_orchestrator_renders_scene_frames_to_mp4() {
    let dir = tempfile::tempdir().expect("tempdir");
    let out_mp4 = dir.path().join("orchestrator.mp4");

    let mut frames = Vec::new();
    for idx in 0..3u32 {
        let mut layer = SceneLayer::new("card", "Card", SceneLayerKind::Design, "").expect("card");
        layer.transform = SceneTransform {
            position: Vector3::new((idx as f32) * 4.0, 0.0, 0.0),
            ..Default::default()
        };
        layer.image_data = Some(image::RgbaImage::from_pixel(
            32,
            32,
            image::Rgba([220, 80, 40, 255]),
        ));
        frames.push(SceneFrame {
            layers: vec![layer],
            camera: CameraState::default(),
            output_size: (64, 64),
            frame_index: idx,
        });
    }

    let cfg = PsdToMp4Config {
        width: 64,
        height: 64,
        ..Default::default()
    };

    let container = RenderContainer::new("ffmpeg", Some("cpu"));
    let resp = container
        .aggregate()
        .execute(RendererRequestVO {
            operation: RendererOperationVO::RenderVideo,
            frames: Some(frames),
            total_frames: 3,
            fps: 30.0,
            output_path: Some(out_mp4.clone()),
            config: Some(cfg),
            progress_callback: None,
        })
        .expect("RenderVideo should succeed");

    let result = resp.result.expect("RenderResultVO present");
    assert_eq!(result.total_frames, 3);
    assert!(out_mp4.is_file());
    assert!(std::fs::metadata(&out_mp4).expect("meta").len() > 0);
}
