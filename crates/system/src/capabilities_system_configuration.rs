//! Local configuration capability for the P0 render controller.

use std::collections::BTreeSet;
use std::env;
use std::fs;
use std::path::{Path, PathBuf};

use psd_shared::taxonomy_common_error::ConfigurationError;
use psd_shared::taxonomy_common_vo::{FilePath, FrameRate};
use psd_shared::taxonomy_xdg_paths_vo::XDGPaths;
use serde_json::{Map, Value};

use crate::contract_system_protocol::ISystemConfigurationProtocol;
use crate::taxonomy_system_constant::{
    CONFIG_ENV_VAR, CONFIG_FILE_NAME, CONFIG_SCHEMA_KEY, CONFIG_SCHEMA_VERSION, DEFAULT_CODEC,
    DEFAULT_CRF, DEFAULT_FRAME_RATE, DEFAULT_OUTPUT_HEIGHT, DEFAULT_OUTPUT_WIDTH,
    DEFAULT_PIXEL_FORMAT, DEFAULT_PRESET, LOCKED_CONFIG_FIELDS, LOCKED_CONFIG_REASON,
    OVERRIDABLE_CONFIG_FIELDS, WORKSPACE_DIR_NAME,
};
use crate::taxonomy_system_error::SystemDomainError;
use crate::taxonomy_system_vo::{
    CodecVO, CrfVO, PixelDimension, PixelFormatVO, PresetVO, SystemConfigVO,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────────────

/// Load typed local configuration from certified defaults and JSON overrides.
#[derive(Debug, Clone, Default)]
pub struct CapabilitiesSystemConfiguration {
    config_path: Option<FilePath>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────────────

impl ISystemConfigurationProtocol for CapabilitiesSystemConfiguration {
    fn load(&self) -> Result<SystemConfigVO, SystemDomainError> {
        let path = self.resolve_path()?;
        let values = Self::read_values(path.as_deref())?;
        let values = Self::check_schema_version(values, path.as_deref())?;
        Self::validate_overrides(&values, path.as_deref())?;
        Self::build_config(&values)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────────────

impl CapabilitiesSystemConfiguration {
    /// Construct a configuration loader with an optional explicit config file path.
    #[must_use]
    pub const fn new(config_path: Option<FilePath>) -> Self {
        Self { config_path }
    }

    fn resolve_path(&self) -> Result<Option<PathBuf>, SystemDomainError> {
        if let Some(cfg_path) = &self.config_path {
            let explicit = expand_tilde(&cfg_path.value);
            if !explicit.is_file() {
                return Err(ConfigurationError::new(format!(
                    "Configuration file not found: {}",
                    explicit.display()
                ))
                .into());
            }
            return Ok(Some(explicit));
        }
        if let Ok(configured) = env::var(CONFIG_ENV_VAR) {
            let trimmed = configured.trim();
            if !trimmed.is_empty() {
                let from_env = expand_tilde(trimmed);
                if !from_env.is_file() {
                    return Err(ConfigurationError::new(format!(
                        "Configuration file not found: {} (from {CONFIG_ENV_VAR})",
                        from_env.display()
                    ))
                    .into());
                }
                return Ok(Some(from_env));
            }
        }
        let mut candidates: Vec<PathBuf> = Vec::new();
        if let Ok(cwd) = env::current_dir() {
            candidates.push(cwd.join(WORKSPACE_DIR_NAME).join(CONFIG_FILE_NAME));
        }
        candidates.push(XDGPaths::config_dir().join(CONFIG_FILE_NAME));
        for sys_dir in XDGPaths::config_dirs() {
            candidates.push(sys_dir.join(CONFIG_FILE_NAME));
        }
        Ok(candidates.into_iter().find(|p| p.is_file()))
    }

    fn read_values(path: Option<&Path>) -> Result<Map<String, Value>, SystemDomainError> {
        let Some(path) = path else {
            return Ok(Map::new());
        };
        let raw = fs::read_to_string(path).map_err(|err| {
            ConfigurationError::new(format!(
                "Failed to read configuration file {}: {err}",
                path.display()
            ))
        })?;
        let decoded: Value = serde_json::from_str(&raw).map_err(|err| {
            ConfigurationError::new(format!("Invalid JSON in {}: {err}", path.display()))
        })?;
        match decoded {
            Value::Object(map) => Ok(map),
            _ => Err(ConfigurationError::new(format!(
                "System configuration must be a JSON object: {}",
                path.display()
            ))
            .into()),
        }
    }

    fn check_schema_version(
        mut values: Map<String, Value>,
        source: Option<&Path>,
    ) -> Result<Map<String, Value>, SystemDomainError> {
        let Some(declared) = values.remove(CONFIG_SCHEMA_KEY) else {
            return Ok(values);
        };
        let origin = source.map_or_else(|| "configuration".to_owned(), |p| p.display().to_string());
        let Some(version) = declared.as_i64() else {
            return Err(ConfigurationError::new(format!(
                "{CONFIG_SCHEMA_KEY} in {origin} must be the integer {CONFIG_SCHEMA_VERSION}, got {declared}"
            ))
            .into());
        };
        if version != CONFIG_SCHEMA_VERSION {
            return Err(ConfigurationError::new(format!(
                "Unsupported config schema {version} in {origin}; this build reads {CONFIG_SCHEMA_VERSION}. Update the file to schema {CONFIG_SCHEMA_VERSION} or run a build that supports {version}"
            ))
            .into());
        }
        Ok(values)
    }

    fn validate_overrides(
        values: &Map<String, Value>,
        source: Option<&Path>,
    ) -> Result<(), SystemDomainError> {
        if values.is_empty() {
            return Ok(());
        }
        let origin = source.map_or_else(|| "configuration".to_owned(), |p| p.display().to_string());
        let keys: BTreeSet<&str> = values.keys().map(String::as_str).collect();
        let locked_set: BTreeSet<&str> = LOCKED_CONFIG_FIELDS.iter().copied().collect();
        let locked: Vec<&str> = keys.intersection(&locked_set).copied().collect();
        if !locked.is_empty() {
            let names = locked.join(", ");
            return Err(ConfigurationError::new(format!(
                "{names} in {origin} belongs to the {LOCKED_CONFIG_REASON} and cannot be configured; remove {names}"
            ))
            .into());
        }
        let overridable_set: BTreeSet<&str> = OVERRIDABLE_CONFIG_FIELDS.iter().copied().collect();
        let unknown: Vec<&str> = keys.difference(&overridable_set).copied().collect();
        if !unknown.is_empty() {
            let mut supported: Vec<&str> = OVERRIDABLE_CONFIG_FIELDS.to_vec();
            supported.sort_unstable();
            return Err(ConfigurationError::new(format!(
                "Unknown configuration keys in {origin}: {}; supported keys: {}",
                unknown.join(", "),
                supported.join(", ")
            ))
            .into());
        }
        Ok(())
    }

    fn build_config(values: &Map<String, Value>) -> Result<SystemConfigVO, SystemDomainError> {
        let data_dir = XDGPaths::data_dir().to_string_lossy().into_owned();
        let preset_val = match values.get("preset") {
            Some(v) => string_value(v, "preset")?,
            None => DEFAULT_PRESET.to_owned(),
        };
        let output_dir_val = match values.get("output_dir") {
            Some(v) => string_value(v, "output_dir")?,
            None => data_dir.clone(),
        };
        let workspace_dir_val = match values.get("workspace_dir") {
            Some(v) => string_value(v, "workspace_dir")?,
            None => data_dir,
        };
        let cleanup_on_failure = match values.get("cleanup_on_failure") {
            Some(v) => bool_value(v, "cleanup_on_failure")?,
            None => true,
        };
        let cfg = SystemConfigVO {
            output_size: PixelDimension::new(DEFAULT_OUTPUT_WIDTH, DEFAULT_OUTPUT_HEIGHT),
            frame_rate: FrameRate::new(DEFAULT_FRAME_RATE),
            codec: CodecVO::new(DEFAULT_CODEC)?,
            crf: CrfVO::new(DEFAULT_CRF),
            preset: PresetVO::new(preset_val)?,
            pixel_format: PixelFormatVO::new(DEFAULT_PIXEL_FORMAT)?,
            output_dir: FilePath::new(output_dir_val),
            workspace_dir: FilePath::new(workspace_dir_val),
            cleanup_on_failure,
        };
        cfg.validate()?;
        Ok(cfg)
    }
}

fn string_value(value: &Value, name: &str) -> Result<String, SystemDomainError> {
    match value.as_str() {
        Some(s) if !s.trim().is_empty() => Ok(s.to_owned()),
        _ => Err(ConfigurationError::new(format!("{name} must be a non-empty string")).into()),
    }
}

fn bool_value(value: &Value, name: &str) -> Result<bool, SystemDomainError> {
    value
        .as_bool()
        .ok_or_else(|| ConfigurationError::new(format!("{name} must be true or false")).into())
}

fn expand_tilde(raw: &str) -> PathBuf {
    if let Some(rest) = raw.strip_prefix("~/")
        && let Ok(home) = env::var("HOME")
    {
        return PathBuf::from(home).join(rest);
    }
    PathBuf::from(raw)
}
