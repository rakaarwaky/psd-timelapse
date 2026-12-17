//! `psd-config` — Configuration crate: read and replace values in configuration files.
//!
//! AES 7-layer crate exposing two capabilities:
//! - `capabilities_config_reader` — read value from configuration file
//! - `capabilities_config_writer` — replace value in configuration file

#![forbid(unsafe_code)]

pub mod agent_config_orchestrator;
pub mod capabilities_config_reader;
pub mod capabilities_config_writer;
pub mod contract_config_aggregate;
pub mod contract_config_protocol;
pub mod taxonomy_config_error;
pub mod taxonomy_config_vo;

pub use agent_config_orchestrator::ConfigOrchestrator;
pub use capabilities_config_reader::CapabilitiesConfigReader;
pub use capabilities_config_writer::CapabilitiesConfigWriter;
pub use contract_config_aggregate::IConfigAggregate;
pub use contract_config_protocol::{IConfigReaderProtocol, IConfigWriterProtocol};
pub use taxonomy_config_error::ConfigError;
pub use taxonomy_config_vo::{
    ConfigKeyVO, ConfigOperationVO, ConfigRequestVO, ConfigResponseVO, ConfigValueVO,
    ConfigWriteResultVO,
};
