//! Capabilities for writing/replacing configuration values.
//!
//! Implements `IConfigWriterProtocol` for the Configuration feature.

use psd_shared::taxonomy_common_vo::FilePath;

use crate::contract_config_protocol::IConfigWriterProtocol;
use crate::taxonomy_config_error::ConfigError;
use crate::taxonomy_config_vo::{ConfigKeyVO, ConfigValueVO, ConfigWriteResultVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability for writing configuration values.
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesConfigWriter;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IConfigWriterProtocol for CapabilitiesConfigWriter {
    fn write_config(
        &self,
        key: &ConfigKeyVO,
        value: &ConfigValueVO,
        config_path: &FilePath,
    ) -> Result<ConfigWriteResultVO, ConfigError> {
        let raw = match std::fs::read_to_string(&config_path.value) {
            Ok(raw) => raw,
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => String::new(),
            Err(error) => {
                return Err(ConfigError::file_read_failed(format!(
                    "failed to read configuration file '{}': {error}",
                    config_path.value
                )));
            }
        };

        let lines: Vec<String> = raw.lines().map(|l| l.to_owned()).collect();
        let mut replaced = false;
        let mut new_lines: Vec<String> = Vec::with_capacity(lines.len() + 1);

        for line in &lines {
            if line.contains(&format!("{}=", key.as_str())) {
                new_lines.push(format!("{}={}", key.as_str(), value.as_str()));
                replaced = true;
            } else {
                new_lines.push(line.clone());
            }
        }

        if !replaced {
            new_lines.push(format!("{}={}", key.as_str(), value.as_str()));
        }

        let new_content = new_lines.join("\n") + "\n";

        let config_file_path = std::path::PathBuf::from(&config_path.value);
        if let Some(parent) = config_file_path.parent().filter(|p| !p.as_os_str().is_empty()) {
            std::fs::create_dir_all(parent).map_err(|error| {
                ConfigError::file_read_failed(format!(
                    "failed to create configuration directory '{}': {error}",
                    parent.display()
                ))
            })?;
        }

        std::fs::write(&config_path.value, new_content).map_err(|error| {
            ConfigError::file_read_failed(format!(
                "failed to write configuration file '{}': {error}",
                config_path.value
            ))
        })?;

        Ok(ConfigWriteResultVO::success())
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesConfigWriter {
    /// Construct a new `CapabilitiesConfigWriter`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
