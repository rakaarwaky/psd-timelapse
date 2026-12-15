//! End-to-end test: load real `fixtures/fx-hoodie.psd`, build `SceneFrame`s, and render MP4.

use std::fs::File;
use std::path::Path;

use craft_media::isobmff::{TrackKind, open as open_mp4};
use psd_compositor::capabilities_software_rasterizer::CapabilitiesSoftwareRasterizer;
use psd_compositor::contract_compositor_protocol::IRasterizerProtocol;
use psd_compositor::load_psd_root_layers;
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind,
};
use psd_render::{
    CapabilitiesRasterizerAdapter, RenderContainer, RendererOperationVO, RendererRequestVO,
};
use psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config;

fn find_top_level_box_offset(bytes: &[u8], tag: &[u8; 4]) -> Option<usize> {
    let mut pos = 0usize;
    while pos + 8 <= bytes.len() {
        let size = u32::from_be_bytes([bytes[pos], bytes[pos + 1], bytes[pos + 2], bytes[pos + 3]])
            as usize;
        if size < 8 || pos + size > bytes.len() {
            break;
        }
        if &bytes[pos + 4..pos + 8] == tag {
            return Some(pos);
        }
        pos += size;
    }
    None
}

#[test]
fn e2e_real_psd_fixture_renders_to_valid_mp4() {
    let fixture = Path::new(env!("CARGO_MANIFEST_DIR")).join("../../fixtures/fx-hoodie.psd");
    assert!(fixture.is_file(), "missing fixture: {}", fixture.display());

    let root_layers = load_psd_root_layers(&fixture, None).expect("load fx-hoodie.psd");
    assert!(!root_layers.is_empty(), "fixture should have layers");

    let mut scene_layers = Vec::new();
    for (idx, (name, (_bounds, record))) in root_layers.iter().take(4).enumerate() {
        let mut layer = SceneLayer::new(
            format!("psd_{idx}"),
            name.clone(),
            SceneLayerKind::Design,
            "",
        )
        .expect("layer");
        layer.image_data = Some(record.image.clone());
        scene_layers.push(layer);
    }

    let frames: Vec<SceneFrame> = (0..2u32)
        .map(|frame_index| SceneFrame {
            layers: scene_layers.clone(),
            camera: CameraState::default(),
            output_size: (64, 64),
            frame_index,
        })
        .collect();

    let cpu_img = CapabilitiesSoftwareRasterizer::new()
        .rasterize(&frames[0])
        .expect("cpu rasterize fixture frame");
    let gpu_img = CapabilitiesRasterizerAdapter::new()
        .rasterize(&frames[0])
        .expect("gpu rasterize fixture frame");
    assert_eq!(cpu_img.dimensions(), (64, 64));
    assert_eq!(gpu_img.dimensions(), (64, 64));
    assert!(
        cpu_img
            .as_raw()
            .as_chunks::<4>()
            .0
            .iter()
            .any(|px| px[3] > 0),
        "rasterized fixture frame should have non-blank pixels"
    );
    let max_diff = cpu_img
        .as_raw()
        .iter()
        .zip(gpu_img.as_raw().iter())
        .map(|(a, b)| a.abs_diff(*b))
        .max()
        .unwrap_or(0);
    assert!(
        max_diff <= 4,
        "CPU/GPU fixture rasterizer parity diff {max_diff} exceeded tolerance"
    );

    let dir = tempfile::tempdir().expect("tempdir");
    let out_mp4 = dir.path().join("fx-hoodie.mp4");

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
            frame_stream: None,
            total_frames: 2,
            fps: 30.0,
            output_path: Some(out_mp4.clone()),
            config: Some(cfg),
            progress_callback: None,
        })
        .expect("e2e fixture render should succeed");

    assert_eq!(resp.result.expect("result").total_frames, 2);
    let raw_mp4 = std::fs::read(&out_mp4).expect("read mp4 bytes");
    let ftyp_off = find_top_level_box_offset(&raw_mp4, b"ftyp").expect("ftyp box");
    let moov_off = find_top_level_box_offset(&raw_mp4, b"moov").expect("moov box");
    let mdat_off = find_top_level_box_offset(&raw_mp4, b"mdat").expect("mdat box");
    assert_eq!(ftyp_off, 0, "ftyp must be first box");
    assert!(
        moov_off < mdat_off,
        "faststart MP4 must place moov ({moov_off}) before mdat ({mdat_off})"
    );

    let file = File::open(&out_mp4).expect("open mp4");
    let mp4 = open_mp4(file).expect("parse mp4");
    assert_eq!(mp4.tracks[0].kind, TrackKind::Video);
    assert_eq!(mp4.tracks[0].samples.len(), 2);
    assert!(
        mp4.tracks[0].samples.iter().all(|s| s.size > 0),
        "every MP4 sample must be non-empty"
    );
}
