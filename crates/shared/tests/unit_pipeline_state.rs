use std::str::FromStr;

use psd_shared::{PipelineProgress, PipelineStage, PsdToMp4Config};

#[test]
fn pipeline_stage_round_trip_and_terminal_flags() {
    let stages = [
        (PipelineStage::Idle, "idle", false),
        (PipelineStage::Queued, "queued", false),
        (PipelineStage::Validating, "validating", false),
        (PipelineStage::Planning, "planning", false),
        (PipelineStage::Animating, "animating", false),
        (PipelineStage::Compositing, "compositing", false),
        (PipelineStage::Encoding, "encoding", false),
        (PipelineStage::Completed, "completed", true),
        (PipelineStage::Failed, "failed", true),
        (PipelineStage::Cancelled, "cancelled", true),
    ];

    for (stage, label, terminal) in stages {
        assert_eq!(stage.as_str(), label);
        assert_eq!(stage.to_string(), label);
        assert_eq!(stage.is_terminal(), terminal);
        assert_eq!(PipelineStage::from_str(label), Ok(stage));
    }
    assert!(PipelineStage::from_str("unknown").is_err());
}

#[test]
fn pipeline_progress_percent_bounds() {
    let zero = PipelineProgress::new(PipelineStage::Idle, 0, 0, "");
    assert_eq!(zero.percent(), 0.0);

    let half = PipelineProgress::new(PipelineStage::Compositing, 5, 10, "half");
    assert_eq!(half.percent(), 50.0);

    let over = PipelineProgress::new(PipelineStage::Encoding, 25, 10, "overflow");
    assert_eq!(over.percent(), 100.0);
}

#[test]
fn psd_to_mp4_config_defaults_and_serde() {
    let cfg = PsdToMp4Config::default();
    assert_eq!(cfg.width, 1080);
    assert_eq!(cfg.height, 1920);
    assert_eq!(cfg.crf, 18);
    assert_eq!(cfg.preset, "veryfast");
    assert_eq!(cfg.codec, "libx264");
    assert!(!cfg.png_sequence);

    let json = serde_json::to_string(&cfg);
    assert!(json.is_ok());
    if let Ok(payload) = json {
        let decoded: Result<PsdToMp4Config, _> = serde_json::from_str(&payload);
        assert_eq!(decoded.ok(), Some(cfg));
    }
}
