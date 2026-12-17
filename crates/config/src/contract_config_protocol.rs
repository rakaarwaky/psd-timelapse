//! Contract protocols for the Configuration feature.
//!
//! One file per member: every protocol class the Configuration boundary publishes
//! lives here. `IConfigAggregate` is the capability seam (AES402 moves every
//! per-stage verb off the single-entry-point `IConfigAggregate::execute` onto
//! it); the remaining classes are the per-capability seams the orchestrator injects.

use psd_shared::taxonomy_common_vo::FilePath;

use crate::taxonomy_config_error::ConfigError;
use crate::taxonomy_config_vo::{ConfigKeyVO, ConfigValueVO, ConfigWriteResultVO};

/// Protocol for reading configuration values from file.
pub trait IConfigReaderProtocol: Send + Sync {
    /// Read a value from configuration file.
    fn read_config(
        &self,
        key: &ConfigKeyVO,
        config_path: &FilePath,
    ) -> Result<ConfigValueVO, ConfigError>;
}

/// Protocol for writing/replacing configuration values.
pub trait IConfigWriterProtocol: Send + Sync {
    /// Replace a value in configuration file.
    fn write_config(
        &self,
        key: &ConfigKeyVO,
        value: &ConfigValueVO,
        config_path: &FilePath,
    ) -> Result<ConfigWriteResultVO, ConfigError>;
}
