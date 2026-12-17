//! Agent orchestrator for the Configuration feature.
//!
//! Coordinates read and write capabilities into the `IConfigAggregate` surface.

use std::sync::Arc;

use crate::contract_config_aggregate::IConfigAggregate;
use crate::contract_config_protocol::{IConfigReaderProtocol, IConfigWriterProtocol};
use crate::taxonomy_config_error::ConfigError;
use crate::taxonomy_config_vo::{
    ConfigOperationVO, ConfigRequestVO, ConfigResponseVO,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Configuration orchestrator implementing the `IConfigAggregate` contract.
pub struct ConfigOrchestrator {
    reader: Arc<dyn IConfigReaderProtocol>,
    writer: Arc<dyn IConfigWriterProtocol>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IConfigAggregate for ConfigOrchestrator {
    fn execute(&self, request: ConfigRequestVO) -> Result<ConfigResponseVO, ConfigError> {
        let key = request.key.ok_or_else(|| {
            ConfigError::invalid_format("configuration request requires a key")
        })?;
        let config_path = request
            .config_path
            .ok_or_else(|| ConfigError::invalid_format("config file path is required"))?;

        match request.operation {
            ConfigOperationVO::Read => {
                let value = self.reader.read_config(&key, &config_path)?;
                Ok(ConfigResponseVO::read_result(value))
            }
            ConfigOperationVO::Write => {
                let value = request
                    .value
                    .ok_or_else(|| ConfigError::invalid_format("write operation requires a value"))?;
                self.writer.write_config(&key, &value, &config_path)?;
                Ok(ConfigResponseVO::write_result())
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
