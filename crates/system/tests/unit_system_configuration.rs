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

#[test]
fn unit_config_rejects_malformed_non_object_wrong_types_and_all_locked_keys() {
    let dir = tempfile::tempdir().expect("tempdir");

    // Malformed JSON
    let bad_json = dir.path().join("bad.json");
    std::fs::write(&bad_json, r#"{not valid json"#).expect("write");
    let err = CapabilitiesSystemConfiguration::new(Some(FilePath::from(bad_json)))
        .load()
        .expect_err("malformed JSON must fail");
    assert!(err.to_string().contains("Invalid"));

    // Non-object JSON
    let array_json = dir.path().join("array.json");
    std::fs::write(&array_json, r#"[1, 2, 3]"#).expect("write");
    let err = CapabilitiesSystemConfiguration::new(Some(FilePath::from(array_json)))
        .load()
        .expect_err("non-object JSON must fail");
    assert!(err.to_string().contains("JSON object"));

    // Wrong field value types
    let bad_bool = dir.path().join("bad_bool.json");
    std::fs::write(&bad_bool, r#"{"cleanup_on_failure": "yes"}"#).expect("write");
    let err = CapabilitiesSystemConfiguration::new(Some(FilePath::from(bad_bool)))
        .load()
        .expect_err("wrong bool type must fail");
    assert!(err.to_string().contains("cleanup_on_failure"));

    let bad_preset = dir.path().join("bad_preset.json");
    std::fs::write(&bad_preset, r#"{"preset": 123}"#).expect("write");
    let err = CapabilitiesSystemConfiguration::new(Some(FilePath::from(bad_preset)))
        .load()
        .expect_err("wrong preset type must fail");
    assert!(err.to_string().contains("preset"));

    // All remaining locked keys
    for (key, val) in [
        ("height", "720"),
        ("fps", "30"),
        ("crf", "23"),
        ("codec", "\"libx265\""),
        ("pixel_format", "\"yuv444p\""),
    ] {
        let locked = dir.path().join(format!("locked_{key}.json"));
        std::fs::write(&locked, format!(r#"{{"{key}": {val}}}"#)).expect("write");
        let err = CapabilitiesSystemConfiguration::new(Some(FilePath::from(locked)))
            .load()
            .expect_err("locked key must fail");
        assert!(
            err.to_string().contains(key),
            "expected error mentioning {key}, got {err}"
        );
    }
}

#[test]
fn unit_config_env_var_discovery_isolated() {
    let dir = tempfile::tempdir().expect("tempdir");
    let cfg_file = dir.path().join("env_config.json");
    std::fs::write(&cfg_file, r#"{"preset": "slow"}"#).expect("write");

    let exe = std::env::current_exe().expect("current_exe");
    let out = std::process::Command::new(&exe)
        .env("PSD_TIMELAPSE_CONFIG_TEST_CHILD", "1")
        .env("PSD_TIMELAPSE_CONFIG", &cfg_file)
        .arg("--exact")
        .arg("unit_config_env_var_child")
        .output()
        .expect("spawn child test");
    assert!(
        out.status.success(),
        "env var child failed: {}",
        String::from_utf8_lossy(&out.stderr)
    );

    let missing_file = dir.path().join("missing_env_config.json");
    let out_missing = std::process::Command::new(&exe)
        .env("PSD_TIMELAPSE_CONFIG_TEST_CHILD", "missing")
        .env("PSD_TIMELAPSE_CONFIG", &missing_file)
        .arg("--exact")
        .arg("unit_config_env_var_child")
        .output()
        .expect("spawn missing child test");
    assert!(
        out_missing.status.success(),
        "missing env var child failed: {}",
        String::from_utf8_lossy(&out_missing.stderr)
    );
}

#[test]
fn unit_config_env_var_child() {
    match std::env::var("PSD_TIMELAPSE_CONFIG_TEST_CHILD").as_deref() {
        Ok("1") => {
            let cfg = CapabilitiesSystemConfiguration::new(None)
                .load()
                .expect("load from PSD_TIMELAPSE_CONFIG");
            assert_eq!(cfg.preset.value, "slow");
        }
        Ok("missing") => {
            let err = CapabilitiesSystemConfiguration::new(None)
                .load()
                .expect_err("missing PSD_TIMELAPSE_CONFIG must error");
            assert!(err.to_string().contains("PSD_TIMELAPSE_CONFIG"));
        }
        _ => {}
    }
}
