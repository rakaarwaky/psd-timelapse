use std::hint::black_box;
use std::str::FromStr;
use std::time::Instant;

use psd_shared::utility_common_layer_name::is_fx_layer;
use psd_shared::{BlendMode, Bounds, PipelineProgress, PipelineStage};

fn main() {
    let iterations: u64 = 100_000;
    let start = Instant::now();

    let mut acc = 0.0_f64;
    for idx in 0..iterations {
        let bounds = Bounds {
            x: 0.0,
            y: 0.0,
            width: 1080.0,
            height: 1920.0,
            angle_degrees: 0.0,
        };
        acc += black_box(bounds.area());

        let progress = PipelineProgress::new(PipelineStage::Compositing, idx, iterations, "");
        acc += black_box(progress.percent());

        if let Ok(mode) = BlendMode::from_str(black_box("multiply")) {
            acc += mode.as_str().len() as f64;
        }
        if is_fx_layer(black_box("[FX]1")) {
            acc += 1.0;
        }
    }

    let elapsed = start.elapsed();
    let _ = black_box(acc);
    println!("bench_shared_vo: {iterations} iterations in {elapsed:?}");
}
