use std::hint::black_box;
use std::path::PathBuf;
use std::time::{Duration, Instant};

use psd_scripting::{CapabilitiesCraftPsdAdapter, IPsdInputProtocol};
use psd_shared::taxonomy_path_vo::PsdFilePathVO;

fn fixture_path(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name)
}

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
        "bench_psd_read::{name}: {iterations} iters (min={min_ms:.3} ms, median={median_ms:.3} ms, mean={mean_ms:.3} ms)"
    );
}

fn main() {
    let fixtures = ["sycan-pants.psd", "sycan-front-shirt.psd", "fx-hoodie.psd"];
    for fixture in fixtures {
        let path = fixture_path(fixture);
        assert!(
            path.is_file(),
            "required benchmark fixture missing: {}",
            path.display()
        );
        let path_vo = PsdFilePathVO::new(path.to_string_lossy().into_owned());
        bench_case(&format!("cold_load_{fixture}"), 1, 3, || {
            let adapter = CapabilitiesCraftPsdAdapter::new();
            let layers = adapter
                .load_psd_for_input(black_box(&path_vo))
                .expect("load_psd_for_input failed in benchmark");
            assert!(
                !layers.is_empty(),
                "expected non-empty layers for {fixture}"
            );
            layers.len()
        });

        let warm_adapter = CapabilitiesCraftPsdAdapter::new();
        let _ = warm_adapter
            .load_psd_for_input(&path_vo)
            .expect("warm_adapter prime failed");
        bench_case(&format!("warm_load_{fixture}"), 1, 5, || {
            let layers = warm_adapter
                .load_psd_for_input(black_box(&path_vo))
                .expect("warm load_psd_for_input failed in benchmark");
            assert!(
                !layers.is_empty(),
                "expected non-empty layers for {fixture}"
            );
            layers.len()
        });
    }
}
