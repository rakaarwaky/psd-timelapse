//! Capabilities for writing/replacing configuration values.
//!
//! Implements `IConfigWriterProtocol` for the Configuration feature.

use std::path::PathBuf;

use crate::contract_config_protocol::IConfigWriterProtocol;
use crate::taxonomy_config_vo::ConfigDomainError;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability for writing configuration values.
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesConfigWriter;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IConfigWriterProtocol for CapabilitiesConfigWriter {
    fn write_config(
        &self,
        key: &str,
        value: &str,
        config_path: &PathBuf,
    ) -> Result<(), ConfigDomainError> {
        let raw = match std::fs::read_to_string(config_path) {
            Ok(raw) => raw,
            Err(error) if error.kind() == std::io::ErrorKind::NotFound => String::new(),
            Err(error) => {
                return Err(ConfigDomainError::new(format!(
                    "failed to read configuration file '{}': {error}",
                    config_path.display()
                )));
            }
        };

        let lines: Vec<String> = raw.lines().map(|l| l.to_owned()).collect();
        let mut replaced = false;
        let mut new_lines: Vec<String> = Vec::with_capacity(lines.len() + 1);

        for line in &lines {
            if line.contains(&format!("{key}=")) {
                new_lines.push(format!("{key}={value}"));
                replaced = true;
            } else {
                new_lines.push(line.clone());
            }
        }

        if !replaced {
            new_lines.push(format!("{key}={value}"));
        }

        let new_content = new_lines.join("\n") + "\n";

        if let Some(parent) = config_path.parent().filter(|p| !p.as_os_str().is_empty()) {
            std::fs::create_dir_all(parent).map_err(|error| {
                ConfigDomainError::new(format!(
                    "failed to create configuration directory '{}': {error}",
                    parent.display()
                ))
            })?;
        }

        std::fs::write(config_path, new_content).map_err(|error| {
            ConfigDomainError::new(format!(
                "failed to write configuration file '{}': {error}",
                config_path.display()
            ))
        })?;

        Ok(())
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
