//! Unit tests for `CapabilitiesSystemProgress`, `CapabilitiesSystemEvidence`, and `CapabilitiesSystemLogging`.

use std::sync::Arc;

use psd_shared::taxonomy_common_vo::{FilePath, Uuid};
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};
use psd_system::{
    CapabilitiesSystemEvidence, CapabilitiesSystemLogging, CapabilitiesSystemProgress,
    ISystemEvidenceProtocol, ISystemLoggingProtocol, ISystemProgressProtocol, MessageVO,
    RunPathsVO,
};
use serde_json::Value;

#[test]
fn unit_progress_is_monotonic_and_freezes_on_failure_or_cancel() {
    let prog = CapabilitiesSystemProgress::new();
    let run_id = Uuid::new();

    let s1 = prog.snapshot(
        run_id,
        PipelineProgress::new(PipelineStage::Compositing, 5, 10, "halfway"),
    );
    assert!(s1.percent() > 50.0);

    // Regression attempt must not lower percent
    let s2 = prog.snapshot(
        run_id,
        PipelineProgress::new(PipelineStage::Planning, 1, 10, "regressed"),
    );
    assert!((s2.percent() - s1.percent()).abs() < f64::EPSILON);

    // Failure freezes at last active percent (not 100%)
    let failed = prog.snapshot(
        run_id,
        PipelineProgress::new(PipelineStage::Failed, 0, 0, "boom"),
    );
    assert!((failed.percent() - s1.percent()).abs() < f64::EPSILON);
    assert!(failed.percent() < 100.0);

    // Completed reaches 100%
    let run_id2 = Uuid::new();
    let done = prog.snapshot(
        run_id2,
        PipelineProgress::new(PipelineStage::Completed, 0, 0, "ok"),
    );
    assert!((done.percent() - 100.0).abs() < f64::EPSILON);
}

#[test]
fn unit_evidence_and_logging_write_structured_records() {
    let dir = tempfile::tempdir().expect("tempdir");
    let app_log = dir.path().join("app.log");
    let logger: Arc<dyn ISystemLoggingProtocol> = Arc::new(CapabilitiesSystemLogging::new(
        "unit_test",
        Some(&app_log),
        1,
    ));
    logger.info("hello from unit test");

    let evidence = CapabilitiesSystemEvidence::new(logger);
    let run_id = Uuid::new();
    let log_path = dir.path().join(format!("{run_id}.jsonl"));
    let paths = RunPathsVO {
        run_id,
        output_path: FilePath::from(dir.path().join("out.mp4")),
        workspace_path: FilePath::from(dir.path().join("ws")),
        log_path: FilePath::from(log_path.clone()),
    };

    assert!(evidence.initialize(&paths).expect("init").value);
    let prog = CapabilitiesSystemProgress::new();
    let snap = prog.snapshot(
        run_id,
        PipelineProgress::new(PipelineStage::Encoding, 2, 4, "encoding"),
    );
    assert!(evidence.record_progress(&snap).value);
    assert!(
        evidence
            .record_error(
                run_id,
                &MessageVO::new("bad frame"),
                "ENCODING_FAILED",
                "encoding"
            )
            .value
    );
    assert!(evidence.flush(run_id).value);
    assert!(!evidence.flush(run_id).value);
    assert_eq!(evidence.log_path(run_id), Some(paths.log_path));

    let raw = std::fs::read_to_string(&log_path).expect("read jsonl");
    let lines: Vec<Value> = raw
        .lines()
        .map(|l| serde_json::from_str(l).expect("valid jsonl line"))
        .collect();
    assert_eq!(lines.len(), 2);
    assert_eq!(lines[0]["status"], "progress");
    assert_eq!(lines[0]["stage"], "encoding");
    assert_eq!(lines[1]["status"], "error");
    assert_eq!(lines[1]["error_code"], "ENCODING_FAILED");
}
