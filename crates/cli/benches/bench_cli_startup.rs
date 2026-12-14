//! Benchmarks for the CLI surface's hot paths (AES704 bench file).
//!
//! These intentionally measure only lightweight in-memory formatting so they
//! run anywhere (`cargo bench -p psd-cli`). The heavier binary-level timing
//! (process startup, PSD parsing) is covered by `scripts/perf_gate.py` at
//! the repository level, not this crate-local bench.

use std::hint::black_box;
use std::time::Instant;

use psd_cli::surface_cli_interactive_command::{
    path_matches, render_banner, render_progress_frame,
};

fn main() {
    // `cargo bench` discovers this via the `harness = false` bench target;
    // a minimal wall-clock loop with `black_box` barriers keeps the benches
    // meaningful without pulling in `criterion` for this printer-only crate.
    let tmp = tempfile::tempdir().expect("tempdir");
    std::fs::write(tmp.path().join("alpha.psd"), b"psd").expect("write psd");
    std::fs::write(tmp.path().join("notes.txt"), b"txt").expect("write txt");
    let psd_prefix = format!("{}/alpha", tmp.path().display());

    let banner = render_banner(black_box(80));
    let progress = render_progress_frame(
        black_box("compositing"),
        black_box(50.0),
        black_box("frame 1/30"),
    );
    let matches = path_matches(black_box(&psd_prefix));
    let _ = black_box((banner.len(), progress.len(), matches.len()));

    let start = Instant::now();
    let mut last_banner = String::new();
    let mut last_progress = String::new();
    let mut last_matches = Vec::new();
    for _ in 0..1_000 {
        last_banner = render_banner(black_box(80));
        last_progress = render_progress_frame(
            black_box("compositing"),
            black_box(50.0),
            black_box("frame 1/30"),
        );
        last_matches = path_matches(black_box(&psd_prefix));
    }
    let elapsed = start.elapsed();

    let acc = last_banner.len() + last_progress.len() + last_matches.len();
    println!(
        "bench_cli_startup: 1000 formatted frames in {elapsed:?} (last-frame byte total {acc})"
    );
    let _ = black_box((last_banner, last_progress, last_matches));
}
