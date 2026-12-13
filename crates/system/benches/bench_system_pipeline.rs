//! Benchmark for `psd-system` progress aggregation and evidence serialization.

use std::time::Instant;

use psd_shared::taxonomy_common_vo::Uuid;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};
use psd_system::{
    CapabilitiesSystemLogging, CapabilitiesSystemProgress, ISystemLoggingProtocol,
    ISystemProgressProtocol,
};

fn main() {
    let progress = CapabilitiesSystemProgress::new();
    let run_id = Uuid::new();
    let logging = CapabilitiesSystemLogging::new("bench_system", None, 1);

    for i in 0..10u64 {
        let snap = progress.snapshot(
            std::hint::black_box(run_id),
            PipelineProgress::new(PipelineStage::Compositing, i, 100, "warmup"),
        );
        std::hint::black_box(snap);
    }

    let start = Instant::now();
    let iterations = 1_000u32;
    for i in 0..iterations {
        let snap = progress.snapshot(
            std::hint::black_box(run_id),
            PipelineProgress::new(
                PipelineStage::Encoding,
                u64::from(i % 100),
                100,
                "encoding frame",
            ),
        );
        std::hint::black_box(snap);
    }
    let elapsed = start.elapsed();
    logging.info(&format!(
        "bench_system_pipeline: {iterations} snapshots in {elapsed:?}"
    ));
    println!(
        "bench_system_pipeline: {iterations} snapshots in {:?} ({:?}/op)",
        elapsed,
        elapsed / iterations
    );
}
