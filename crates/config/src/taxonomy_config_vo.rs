//! Configuration value objects and error types.

use psd_shared::taxonomy_common_vo::{ErrorMessage, FilePath};
use serde::{Deserialize, Serialize};
use thiserror::Error;

/// Domain error for configuration operations.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Configuration error: {0}")]
pub struct ConfigDomainError(pub ErrorMessage);

impl ConfigDomainError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

impl From<ErrorMessage> for ConfigDomainError {
    fn from(msg: ErrorMessage) -> Self {
        Self::new(msg)
    }
}

impl From<&str> for ConfigDomainError {
    fn from(s: &str) -> Self {
        Self::new(ErrorMessage::new(s))
    }
}

impl From<String> for ConfigDomainError {
    fn from(s: String) -> Self {
        Self::new(ErrorMessage::new(s))
    }
}

/// Operation verbs for the Configuration feature.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ConfigOperationVO {
    /// Read a value from configuration.
    Read,
    /// Replace a value in configuration.
    Write,
}

/// One requested Configuration verb and its operands.
#[derive(Debug, Clone)]
pub struct ConfigRequestVO {
    /// The operation to dispatch.
    pub operation: ConfigOperationVO,
    /// The configuration key to read or write.
    pub key: Option<String>,
    /// The value to write (for Write operation).
    pub value: Option<String>,
    /// Optional file path for configuration file location.
    pub config_path: Option<FilePath>,
}

impl ConfigRequestVO {
    #[must_use]
    pub fn new(operation: ConfigOperationVO) -> Self {
        Self {
            operation,
            key: None,
            value: None,
            config_path: None,
        }
    }

    #[must_use]
    pub fn with_key(mut self, key: String) -> Self {
        self.key = Some(key);
        self
    }

    #[must_use]
    pub fn with_value(mut self, value: String) -> Self {
        self.value = Some(value);
        self
    }

    #[must_use]
    pub fn with_config_path(mut self, path: FilePath) -> Self {
        self.config_path = Some(path);
        self
    }
}

/// Response envelope wrapping Configuration operation results.
#[derive(Debug, Clone)]
pub struct ConfigResponseVO {
    /// The operation performed.
    pub operation: ConfigOperationVO,
    /// The value read (for Read operation).
    pub value: Option<String>,
    /// Confirmation of write success.
    pub written: bool,
}

impl ConfigResponseVO {
    #[must_use]
    pub fn new(operation: ConfigOperationVO) -> Self {
        Self {
            operation,
            value: None,
            written: false,
        }
    }

    #[must_use]
    pub fn with_value(mut self, value: String) -> Self {
        self.value = Some(value);
        self
    }

    #[must_use]
    pub fn with_written(mut self) -> Self {
        self.written = true;
        self
    }
}
