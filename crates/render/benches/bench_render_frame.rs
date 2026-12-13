//! Benchmark for `psd-render` frame rasterization.

use std::time::Instant;

use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SceneLayerKind,
};
use psd_render::{CapabilitiesFrameRasterizer, IFrameRasterizerProtocol};

fn main() {
    let mut layer =
        SceneLayer::new("bench_layer", "Bench", SceneLayerKind::Design, "").expect("bench layer");
    layer.image_data = Some(image::RgbaImage::from_pixel(
        128,
        128,
        image::Rgba([180, 120, 60, 255]),
    ));
    let frame = SceneFrame {
        layers: vec![layer],
        camera: CameraState::default(),
        output_size: (256, 256),
        frame_index: 0,
    };

    let rasterizer = CapabilitiesFrameRasterizer::default();
    for _ in 0..3 {
        let warmup = rasterizer
            .rasterize(std::hint::black_box(&frame))
            .expect("warmup rasterize");
        std::hint::black_box(warmup);
    }

    let start = Instant::now();
    let iterations = 10;
    for _ in 0..iterations {
        let out = rasterizer
            .rasterize(std::hint::black_box(&frame))
            .expect("rasterize");
        std::hint::black_box(out);
    }
    let elapsed = start.elapsed();
    println!(
        "bench_render_frame: {iterations} frames in {:?} ({:?}/frame)",
        elapsed,
        elapsed / iterations
    );
}
