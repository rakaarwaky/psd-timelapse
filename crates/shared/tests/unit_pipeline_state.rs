use std::str::FromStr;

use psd_shared::{
    DEFAULT_ENCODER_PRESET, DEFAULT_HEIGHT, DEFAULT_VIDEO_CODEC, DEFAULT_WIDTH, PipelineProgress,
    PipelineStage, PsdToMp4Config,
};

#[test]
fn pipeline_stage_round_trip_and_terminal_flags() {
    assert_eq!(PipelineStage::default(), PipelineStage::Idle);
    assert_eq!(
        PipelineStage::from_str("  Compositing  "),
        Ok(PipelineStage::Compositing)
    );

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

        let serialized = serde_json::to_string(&stage).expect("stage should serialize");
        assert_eq!(serialized, format!("\"{label}\""));
        let decoded: PipelineStage =
            serde_json::from_str(&serialized).expect("stage should deserialize");
        assert_eq!(decoded, stage);
    }
    assert!(PipelineStage::from_str("unknown").is_err());
}

#[test]
fn pipeline_progress_percent_bounds() {
    let zero = PipelineProgress::new(PipelineStage::Idle, 0, 0, "");
    assert_eq!(zero.percent(), 0.0);

    let nonzero_of_zero = PipelineProgress::new(PipelineStage::Planning, 5, 0, "");
    assert_eq!(nonzero_of_zero.percent(), 0.0);

    let zero_of_ten = PipelineProgress::new(PipelineStage::Planning, 0, 10, "");
    assert_eq!(zero_of_ten.percent(), 0.0);

    let half = PipelineProgress::new(PipelineStage::Compositing, 5, 10, "half");
    assert_eq!(half.percent(), 50.0);

    let exact_full = PipelineProgress::new(PipelineStage::Compositing, 10, 10, "done");
    assert_eq!(exact_full.percent(), 100.0);

    let over = PipelineProgress::new(PipelineStage::Encoding, 25, 10, "overflow");
    assert_eq!(over.percent(), 100.0);
}

#[test]
fn psd_to_mp4_config_defaults_and_serde() {
    let cfg = PsdToMp4Config::default();
    assert_eq!(cfg.width, DEFAULT_WIDTH);
    assert_eq!(cfg.height, DEFAULT_HEIGHT);
    assert_eq!(cfg.crf, 18);
    assert_eq!(cfg.preset, DEFAULT_ENCODER_PRESET);
    assert_eq!(cfg.codec, DEFAULT_VIDEO_CODEC);
    assert!(!cfg.png_sequence);

    let payload = serde_json::to_string(&cfg).expect("config should serialize");
    let decoded: PsdToMp4Config =
        serde_json::from_str(&payload).expect("config should deserialize");
    assert_eq!(decoded, cfg);

    // Partial JSON deserialization falls back to Default for omitted fields
    let partial: PsdToMp4Config = serde_json::from_str(r#"{"crf": 20, "png_sequence": true}"#)
        .expect("partial config should deserialize");
    assert_eq!(
        partial,
        PsdToMp4Config {
            crf: 20,
            png_sequence: true,
            ..PsdToMp4Config::default()
        }
    );

    let empty: PsdToMp4Config =
        serde_json::from_str("{}").expect("empty object should deserialize to defaults");
    assert_eq!(empty, PsdToMp4Config::default());
}
