//! Capabilities for reading configuration values from file.
//!
//! Implements `IConfigReaderProtocol` for the Configuration feature.

use psd_shared::taxonomy_common_vo::FilePath;

use crate::contract_config_protocol::IConfigReaderProtocol;
use crate::taxonomy_config_error::ConfigError;
use crate::taxonomy_config_vo::{ConfigKeyVO, ConfigValueVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability for reading configuration values.
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesConfigReader;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IConfigReaderProtocol for CapabilitiesConfigReader {
    fn read_config(
        &self,
        key: &ConfigKeyVO,
        config_path: &FilePath,
    ) -> Result<ConfigValueVO, ConfigError> {
        let raw = std::fs::read_to_string(&config_path.value)
            .map_err(|error| {
                ConfigError::file_read_failed(format!(
                    "failed to read configuration file '{}': {error}",
                    config_path.value
                ))
            })?;

        let line = raw
            .lines()
            .find(|l| l.contains(&format!("{}=", key.as_str())))
            .ok_or_else(|| ConfigError::key_not_found(key.as_str()))?;

        let value = line
            .split_once('=')
            .map(|(_, v)| v.trim().to_owned())
            .filter(|v| !v.is_empty())
            .ok_or_else(|| {
                ConfigError::invalid_format(
                    "configuration value for key is not in key=value format",
                )
            })?;

        Ok(ConfigValueVO::new(value))
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesConfigReader {
    /// Construct a new `CapabilitiesConfigReader`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
