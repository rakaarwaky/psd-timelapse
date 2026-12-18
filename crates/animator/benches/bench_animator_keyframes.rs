use std::hint::black_box;
use std::time::{Duration, Instant};

use psd_animator::contract_animator_protocol::{IAnimateBrushProtocol, IDragPathGeneratorProtocol};
use psd_animator::taxonomy_animator_vo::{
    BrushKeyframeVO, DragKeyframeVO, FrameNumber, FrameRangeVO, SourceDirectionVO,
};
use psd_animator::{BrushPathAnimator, DragPathAnimator};
use psd_shared::taxonomy_common_vo::Rect2D;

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
        "bench_animator_keyframes::{name}: {iterations} iters (min={min_ms:.3} ms, median={median_ms:.3} ms, mean={mean_ms:.3} ms)"
    );
}

fn brush_range() -> FrameRangeVO {
    FrameRangeVO::new(FrameNumber::new(0), FrameNumber::new(60))
}

fn drag_range() -> FrameRangeVO {
    FrameRangeVO::new(FrameNumber::new(1), FrameNumber::new(180))
}

fn brush_bounds() -> Rect2D {
    Rect2D {
        x: 100.0,
        y: 200.0,
        width: 300.0,
        height: 400.0,
    }
}

fn drag_bounds() -> Rect2D {
    Rect2D {
        x: 400.0,
        y: 500.0,
        width: 250.0,
        height: 150.0,
    }
}

fn main() {
    let brush = BrushPathAnimator::new();
    let drag = DragPathAnimator::new();
    let range = brush_range();
    let bounds = brush_bounds();

    bench_case("brush_60_frames", 3, 200, || {
        let (motion, brush_keys) = brush
            .generate_brush_path(black_box(bounds), black_box(range.clone()))
            .expect("generate_brush_path");
        assert!(!motion.is_empty() && !brush_keys.is_empty());
        motion.len() + brush_keys.len()
    });

    let direction = SourceDirectionVO::new("bottom-right");
    let drag_range = drag_range();
    let drag_bounds = drag_bounds();

    bench_case("drag_180_frames", 3, 100, || {
        let (motion, drag_keys) = drag.generate_drag_path(
            black_box(direction.clone()),
            black_box(drag_bounds),
            black_box(drag_range.clone()),
        );
        assert!(!motion.is_empty() && !drag_keys.is_empty());
        motion.len() + drag_keys.len()
    });

    // Keyframe-shape invariants for a long sweep.
    let (motion, brush_keys) = brush
        .generate_brush_path(bounds, brush_range())
        .expect("generate_brush_path");
    assert!(motion.len() == brush_keys.len());
    assert!(motion.last().is_some_and(|k| k.frame == 60));
    let _ = BrushKeyframeVO::new(0, 0.0, 0.0, 0.0);
    let _ = DragKeyframeVO::new(0, 0.0, 0.0);
}
