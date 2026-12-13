//! Unit tests for `CapabilitiesSystemConfiguration` (FR-SYSTEM-001).

use psd_shared::taxonomy_common_vo::FilePath;
use psd_system::{
    CapabilitiesSystemConfiguration, DEFAULT_CODEC, DEFAULT_CRF, DEFAULT_OUTPUT_HEIGHT,
    DEFAULT_OUTPUT_WIDTH, DEFAULT_PIXEL_FORMAT, DEFAULT_PRESET, ISystemConfigurationProtocol,
};

#[test]
fn unit_config_defaults_and_valid_overrides() {
    let dir = tempfile::tempdir().expect("tempdir");
    let cfg_file = dir.path().join("config.json");
    std::fs::write(
        &cfg_file,
        r#"{
            "schema_version": 1,
            "preset": "fast",
            "cleanup_on_failure": false
        }"#,
    )
    .expect("write config");

    let loader = CapabilitiesSystemConfiguration::new(Some(FilePath::from(cfg_file)));
    let cfg = loader.load().expect("load valid config");
    assert_eq!(cfg.output_size.width, DEFAULT_OUTPUT_WIDTH);
    assert_eq!(cfg.output_size.height, DEFAULT_OUTPUT_HEIGHT);
    assert_eq!(cfg.codec.value, DEFAULT_CODEC);
    assert_eq!(cfg.crf.value, DEFAULT_CRF);
    assert_eq!(cfg.pixel_format.value, DEFAULT_PIXEL_FORMAT);
    assert_eq!(cfg.preset.value, "fast");
    assert!(!cfg.cleanup_on_failure);
}

#[test]
fn unit_config_rejects_missing_explicit_file() {
    let dir = tempfile::tempdir().expect("tempdir");
    let missing = dir.path().join("does-not-exist.json");
    let loader = CapabilitiesSystemConfiguration::new(Some(FilePath::from(missing)));
    let err = loader.load().expect_err("missing file must error");
    assert!(err.to_string().contains("not found"));
}

#[test]
fn unit_config_rejects_locked_fields_and_unknown_keys_and_bad_schema() {
    let dir = tempfile::tempdir().expect("tempdir");

    let locked_file = dir.path().join("locked.json");
    std::fs::write(&locked_file, r#"{"width": 720}"#).expect("write");
    let err = CapabilitiesSystemConfiguration::new(Some(FilePath::from(locked_file)))
        .load()
        .expect_err("locked field must be rejected");
    assert!(err.to_string().contains("width"));

    let unknown_file = dir.path().join("unknown.json");
    std::fs::write(&unknown_file, r#"{"mystery_key": 123}"#).expect("write");
    let err = CapabilitiesSystemConfiguration::new(Some(FilePath::from(unknown_file)))
        .load()
        .expect_err("unknown key must be rejected");
    assert!(err.to_string().contains("mystery_key"));

    let schema_file = dir.path().join("schema.json");
    std::fs::write(&schema_file, r#"{"schema_version": 99, "mystery_key": 1}"#).expect("write");
    let err = CapabilitiesSystemConfiguration::new(Some(FilePath::from(schema_file)))
        .load()
        .expect_err("unsupported schema must fail before unknown keys");
    assert!(err.to_string().contains("Unsupported config schema 99"));

    let empty_file = dir.path().join("empty.json");
    std::fs::write(&empty_file, r#"{}"#).expect("write");
    let cfg = CapabilitiesSystemConfiguration::new(Some(FilePath::from(empty_file)))
        .load()
        .expect("empty object uses defaults");
    assert_eq!(cfg.preset.value, DEFAULT_PRESET);
}
