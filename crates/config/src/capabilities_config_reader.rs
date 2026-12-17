//! Capabilities for reading configuration values from file.
//!
//! Implements `IConfigReaderProtocol` for the Configuration feature.

use std::path::PathBuf;

use crate::contract_config_protocol::IConfigReaderProtocol;
use crate::taxonomy_config_vo::ConfigDomainError;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability for reading configuration values.
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesConfigReader;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IConfigReaderProtocol for CapabilitiesConfigReader {
    fn read_config(&self, key: &str, config_path: &PathBuf) -> Result<String, ConfigDomainError> {
        let raw = std::fs::read_to_string(config_path).map_err(|error| {
            ConfigDomainError::new(format!(
                "failed to read configuration file '{}': {error}",
                config_path.display()
            ))
        })?;

        let line = raw
            .lines()
            .find(|l| l.contains(&format!("{key}=")))
            .ok_or_else(|| {
                ConfigDomainError::new(format!(
                    "configuration key '{key}' not found in '{}'",
                    config_path.display()
                ))
            })?;

        let value = line
            .split_once('=')
            .map(|(_, v)| v.trim().to_owned())
            .ok_or_else(|| {
                ConfigDomainError::new(format!(
                    "configuration value for key '{key}' is not in key=value format"
                ))
            })?;

        Ok(value)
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
