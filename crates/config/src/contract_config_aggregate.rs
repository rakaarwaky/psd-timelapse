//! Public aggregate contract for the Configuration feature.
//!
//! AES402: exactly one public `execute` entry point over the feature. The
//! per-stage verbs live on the `IConfigReaderProtocol` and `IConfigWriterProtocol`
//! seams (`contract_config_protocol.rs`); the concrete orchestrator's `execute`
//! dispatches on the request operation enum and delegates to its own capability.

use crate::taxonomy_config_error::ConfigError;
use crate::taxonomy_config_vo::{ConfigRequestVO, ConfigResponseVO};

/// Single entry point over the Configuration feature.
pub trait IConfigAggregate: Send + Sync {
    /// Run one requested Configuration verb and return its response envelope.
    fn execute(&self, request: ConfigRequestVO) -> Result<ConfigResponseVO, ConfigError>;
}
