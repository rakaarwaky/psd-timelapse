//! Benchmark suite for `psd-compositor` CPU frame rasterization and warp math.

use std::hint::black_box;
use std::time::{Duration, Instant};

use image::{ImageBuffer, Rgba};
use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, Scale3, SceneFrame, SceneLayer, SceneLayerKind, SceneTransform, Vector3,
};
use psd_compositor::{blend_nonnormal, find_perspective_coeffs, render_scene_software};

fn bench_case<F: FnMut() -> usize>(name: &str, warmup: usize, iterations: usize, mut f: F) {
    assert!(iterations > 0, "benchmark iterations must be > 0");
    let mut acc = 0usize;
    for _ in 0..warmup {
        acc = acc.wrapping_add(f());
    }
    let _ = black_box(acc);

    let mut samples: Vec<Duration> = Vec::with_capacity(iterations);
    let mut measured = 0usize;
    for _ in 0..iterations {
        let start = Instant::now();
        measured = measured.wrapping_add(f());
        samples.push(start.elapsed());
    }
    let _ = black_box(measured);

    samples.sort_unstable();
    let min_ms = samples[0].as_secs_f64() * 1000.0;
    let median_ms = samples[iterations / 2].as_secs_f64() * 1000.0;
    let mean_ms =
        (samples.iter().map(Duration::as_secs_f64).sum::<f64>() * 1000.0) / (iterations as f64);
    println!(
        "bench_compositor_frame::{name}: {iterations} iters (min={min_ms:.3} ms, median={median_ms:.3} ms, mean={mean_ms:.3} ms)"
    );
}

fn main() {
    let mut layer =
        SceneLayer::new("art", "Art", SceneLayerKind::Design, String::new()).expect("valid layer");
    layer.transform = SceneTransform::new(
        Vector3::new(0.0, 0.0, 0.0),
        Default::default(),
        Scale3::new(1.0, 1.0, 1.0),
    );
    layer.image_data = Some(ImageBuffer::from_pixel(
        128,
        128,
        Rgba([120, 180, 220, 255]),
    ));
    let camera = CameraState::canonical();
    let frame = SceneFrame::new(vec![layer], camera, (256, 256), 0).expect("valid frame");

    bench_case("software_rasterize_256x256", 2, 20, || {
        let img = render_scene_software(black_box(&frame), None);
        img.as_raw().len()
    });

    let base = ImageBuffer::from_pixel(128, 128, Rgba([200, 150, 100, 255]));
    let ovl = ImageBuffer::from_pixel(128, 128, Rgba([100, 120, 180, 200]));
    bench_case("blend_nonnormal_multiply_128x128", 2, 50, || {
        let out = blend_nonnormal(black_box(&base), black_box(&ovl), "multiply").expect("blend");
        out.as_raw().len()
    });

    let src = [(0.0, 0.0), (0.0, 128.0), (128.0, 128.0), (128.0, 0.0)];
    let dst = [(10.0, 12.0), (8.0, 130.0), (140.0, 126.0), (132.0, 14.0)];
    bench_case("find_perspective_coeffs", 5, 200, || {
        let coeffs = find_perspective_coeffs(black_box(src), black_box(dst));
        coeffs.len()
    });
}
