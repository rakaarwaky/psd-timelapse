//! Benchmark for `psd-system` progress aggregation and evidence serialization.

use std::sync::Arc;
use std::time::Instant;

use psd_shared::taxonomy_common_vo::{FilePath, Uuid};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};
use psd_system::{
    CapabilitiesSystemEvidence, CapabilitiesSystemLogging, CapabilitiesSystemProgress,
    ISystemEvidenceProtocol, ISystemLoggingProtocol, ISystemProgressProtocol, RunPathsVO,
};

fn main() {
    let progress = CapabilitiesSystemProgress::new();
    let run_id = Uuid::new();
    let logging: Arc<dyn ISystemLoggingProtocol> =
        Arc::new(CapabilitiesSystemLogging::new("bench_system", None, 1));

    for i in 0..10u64 {
        let snap = progress.snapshot(
            std::hint::black_box(run_id),
            PipelineProgress::new(PipelineStage::Compositing, i, 100, "warmup"),
        );
        std::hint::black_box(snap);
    }

    let start = Instant::now();
    let iterations = 1_000u32;
    let mut last_snap = None;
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
        last_snap = Some(std::hint::black_box(snap));
    }
    let elapsed = start.elapsed();

    let dir = tempfile::tempdir().expect("tempdir");
    let evidence = CapabilitiesSystemEvidence::new(Arc::clone(&logging));
    let paths = RunPathsVO {
        run_id,
        output_path: FilePath::from(dir.path().join("out.mp4")),
        workspace_path: FilePath::from(dir.path().join("ws")),
        log_path: FilePath::from(dir.path().join("evidence.jsonl")),
    };
    evidence.initialize(&paths).expect("initialize evidence");
    let snap = last_snap.expect("last_snap");
    let ev_start = Instant::now();
    for _ in 0..iterations {
        evidence.record_progress(std::hint::black_box(&snap));
    }
    let flushed = evidence.flush(run_id);
    std::hint::black_box(flushed);
    let ev_elapsed = ev_start.elapsed();

    logging.info(&format!(
        "bench_system_pipeline: {iterations} snapshots in {elapsed:?}; {iterations} evidence records in {ev_elapsed:?}"
    ));
    println!(
        "bench_system_pipeline: {iterations} snapshots in {:?} ({:?}/op); {iterations} evidence records in {:?} ({:?}/op)",
        elapsed,
        elapsed / iterations,
        ev_elapsed,
        ev_elapsed / iterations
    );
}
