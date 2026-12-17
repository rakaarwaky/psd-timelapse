//! Agent orchestrator for the Configuration feature.
//!
//! Coordinates read and write capabilities into the `IConfigAggregate` surface.

use std::path::PathBuf;
use std::sync::Arc;

use crate::contract_config_aggregate::IConfigAggregate;
use crate::contract_config_protocol::{IConfigReaderProtocol, IConfigWriterProtocol};
use crate::taxonomy_config_vo::{
    ConfigDomainError, ConfigOperationVO, ConfigRequestVO, ConfigResponseVO,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Configuration orchestrator implementing the `IConfigAggregate` contract.
pub struct ConfigOrchestrator {
    reader: Arc<dyn IConfigReaderProtocol>,
    writer: Arc<dyn IConfigWriterProtocol>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IConfigAggregate for ConfigOrchestrator {
    fn execute(&self, request: ConfigRequestVO) -> Result<ConfigResponseVO, ConfigDomainError> {
        let key = request
            .key
            .as_deref()
            .ok_or_else(|| ConfigDomainError::new("configuration request requires a key"))?;
        let config_path = request
            .config_path
            .as_ref()
            .map(|p| p.value.parse::<PathBuf>())
            .transpose()
            .map_err(|_| ConfigDomainError::new("invalid configuration file path"))?
            .unwrap_or_else(|| PathBuf::from(".config"));

        match request.operation {
            ConfigOperationVO::Read => {
                let value = self.reader.read_config(key, &config_path)?;
                Ok(ConfigResponseVO::new(ConfigOperationVO::Read).with_value(value))
            }
            ConfigOperationVO::Write => {
                let value = request
                    .value
                    .as_deref()
                    .ok_or_else(|| ConfigDomainError::new("write operation requires a value"))?;
                self.writer.write_config(key, value, &config_path)?;
                Ok(ConfigResponseVO::new(ConfigOperationVO::Write).with_written())
            }
        }
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl ConfigOrchestrator {
    #[must_use]
    pub fn new(
        reader: Arc<dyn IConfigReaderProtocol>,
        writer: Arc<dyn IConfigWriterProtocol>,
    ) -> Self {
        Self { reader, writer }
    }
}
