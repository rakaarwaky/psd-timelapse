use std::hint::black_box;
use std::str::FromStr;
use std::time::Instant;

use psd_shared::{BlendMode, Bounds, PipelineProgress, PipelineStage, is_fx_layer};

fn bench_case<F: FnMut(u64) -> f64>(name: &str, warmup: u64, iterations: u64, mut f: F) {
    let mut acc = 0.0_f64;
    for idx in 0..warmup {
        acc += f(idx);
    }
    let _ = black_box(acc);

    let start = Instant::now();
    let mut measured = 0.0_f64;
    for idx in 0..iterations {
        measured += f(idx);
    }
    let elapsed = start.elapsed();
    let _ = black_box(measured);
    let ns_per_iter = elapsed.as_nanos() as f64 / iterations as f64;
    println!(
        "bench_shared_vo::{name}: {iterations} iters in {elapsed:?} ({ns_per_iter:.2} ns/iter)"
    );
}

fn main() {
    let warmup: u64 = 10_000;
    let iterations: u64 = 100_000;

    let bounds = Bounds {
        x: 0.0,
        y: 0.0,
        width: 1080.0,
        height: 1920.0,
        angle_degrees: 0.0,
    };
    bench_case("bounds_area", warmup, iterations, |_| {
        black_box(bounds).area()
    });

    bench_case("pipeline_progress_percent", warmup, iterations, |idx| {
        let progress = PipelineProgress::new(PipelineStage::Compositing, idx, iterations, "");
        black_box(progress).percent()
    });

    bench_case("blend_mode_from_str", warmup, iterations, |_| {
        BlendMode::from_str(black_box("multiply"))
            .map(|mode| mode.as_str().len() as f64)
            .unwrap_or(0.0)
    });

    bench_case("is_fx_layer", warmup, iterations, |_| {
        if is_fx_layer(black_box("[FX]1")) {
            1.0
        } else {
            0.0
        }
    });
}
