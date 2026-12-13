use std::hint::black_box;
use std::path::PathBuf;
use std::time::Instant;

use psd_scripting::{CapabilitiesCraftPsdAdapter, IPsdInputProtocol};
use psd_shared::taxonomy_path_vo::PsdFilePathVO;

fn fixture_path(name: &str) -> PathBuf {
    PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("../../fixtures")
        .join(name)
}

fn bench_case<F: FnMut() -> usize>(name: &str, warmup: usize, iterations: usize, mut f: F) {
    let mut acc = 0usize;
    for _ in 0..warmup {
        acc = acc.wrapping_add(f());
    }
    let _ = black_box(acc);

    let start = Instant::now();
    let mut measured = 0usize;
    for _ in 0..iterations {
        measured = measured.wrapping_add(f());
    }
    let elapsed = start.elapsed();
    let _ = black_box(measured);
    let ms_per_iter = (elapsed.as_secs_f64() * 1000.0) / (iterations as f64);
    println!(
        "bench_psd_read::{name}: {iterations} iters in {elapsed:?} ({ms_per_iter:.3} ms/iter)"
    );
}

fn main() {
    let fixtures = ["sycan-pants.psd", "sycan-front-shirt.psd", "fx-hoodie.psd"];
    for fixture in fixtures {
        let path = fixture_path(fixture);
        if !path.is_file() {
            println!("bench_psd_read::{fixture}: skipped (fixture missing)");
            continue;
        }
        let path_vo = PsdFilePathVO::new(path.to_string_lossy().into_owned());
        bench_case(&format!("cold_load_{fixture}"), 1, 3, || {
            let adapter = CapabilitiesCraftPsdAdapter::new();
            adapter
                .load_psd_for_input(black_box(&path_vo))
                .map(|layers| layers.len())
                .unwrap_or(0)
        });
    }
}
