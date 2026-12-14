//! Benchmarks for the CLI surface's hot paths (AES704 bench file).
//!
//! These intentionally measure only lightweight in-memory formatting so they
//! run anywhere (`cargo bench -p psd-cli`). The heavier binary-level timing
//! (process startup, PSD parsing) is covered by `scripts/perf_gate.py` at
//! the repository level, not this crate-local bench.

use psd_cli::surface_cli_interactive_command::{
    path_matches, render_banner, render_progress_frame,
};

fn main() {
    // `cargo bench` discovers this via the `harness = false` bench target;
    // a minimal wall-clock loop keeps the benches meaningful without pulling
    // in `criterion` for this printer-only crate.
    let start = std::time::Instant::now();
    for _ in 0..1_000 {
        let _ = render_banner(80);
    }
    let banner_elapsed = start.elapsed();

    let start = std::time::Instant::now();
    for _ in 0..1_000 {
        let _ = render_progress_frame("compositing", 50.0, "frame 1/30", 80);
    }
    let progress_elapsed = start.elapsed();

    let start = std::time::Instant::now();
    for _ in 0..1_000 {
        let _ = path_matches("/fixtures/fx");
    }
    let matches_elapsed = start.elapsed();

    println!(
        "bench_cli_startup: banner(1000)={banner_elapsed:?} progress(1000)={progress_elapsed:?} matches(1000)={matches_elapsed:?}"
    );
}
