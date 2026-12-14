//! Benchmark suite for `psd-debug` checkerboard, safe-area grid, and contact sheet.

use std::hint::black_box;
use std::time::{Duration, Instant};

use image::RgbaImage;
use psd_debug::{
    DEBUG_OUTPUT_SIZE, SafeAreaRegionsVO, checkerboard, draw_safe_area_grid,
    render_debug_contact_sheet,
};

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
        "bench_debug_visualizer::{name}: {iterations} iters (min={min_ms:.3} ms, median={median_ms:.3} ms, mean={mean_ms:.3} ms)"
    );
}

fn main() {
    let regions = SafeAreaRegionsVO {
        output: (0, 0, DEBUG_OUTPUT_SIZE.0 as i32, DEBUG_OUTPUT_SIZE.1 as i32),
        document_viewport: (64, 60, 760, 1920),
        document_safe: (76, 72, 748, 1908),
    };

    bench_case("checkerboard_1080x1920", 1, 5, || {
        let img = checkerboard(DEBUG_OUTPUT_SIZE, 32);
        img.as_raw().len()
    });

    let mut canvas: RgbaImage = checkerboard(DEBUG_OUTPUT_SIZE, 32);
    bench_case("draw_safe_area_grid_1080x1920", 1, 5, || {
        draw_safe_area_grid(&mut canvas, &regions, 12, 30.0);
        canvas.as_raw().len()
    });

    let frames: Vec<(usize, RgbaImage)> = (0..5)
        .map(|idx| (idx * 10, checkerboard((540, 960), 32)))
        .collect();
    bench_case("render_debug_contact_sheet_5x", 1, 5, || {
        let sheet = render_debug_contact_sheet(&frames, (216, 384), 34);
        sheet.as_raw().len()
    });
}
