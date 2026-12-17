//! `psd-config` — Configuration value objects for the taxonomy layer.
//!
//! AES701: pure value objects, immutable, no I/O.
//! Public/domain fields avoid raw primitives; use other VOs.

use std::fmt;

use psd_shared::taxonomy_common_vo::FilePath;
use serde::{Deserialize, Serialize};

/// The configuration key to read or write.
#[derive(Debug, Clone, PartialEq, Eq, Hash)]
pub struct ConfigKeyVO(String);

impl ConfigKeyVO {
    /// Construct a `ConfigKeyVO` from a key string.
    #[must_use]
    pub fn new(key: impl Into<String>) -> Self {
        Self(key.into())
    }

    /// Return the key as a string slice.
    #[must_use]
    pub fn as_str(&self) -> &str {
        &self.0
    }
}

impl fmt::Display for ConfigKeyVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

/// The value to read from or write to a configuration file.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ConfigValueVO(String);

impl ConfigValueVO {
    /// Construct a `ConfigValueVO` from a value string.
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self(value.into())
    }

    /// Return the value as a string slice.
    #[must_use]
    pub fn as_str(&self) -> &str {
        &self.0
    }
}

impl fmt::Display for ConfigValueVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

/// Confirmation that a configuration write succeeded.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct ConfigWriteResultVO {
    /// Whether the write completed successfully.
    pub written: bool,
}

impl ConfigWriteResultVO {
    /// Construct a success result.
    #[must_use]
    pub fn success() -> Self {
        Self { written: true }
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

impl fmt::Display for ConfigOperationVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Read => write!(f, "read"),
            Self::Write => write!(f, "write"),
        }
    }
}

/// One requested Configuration verb and its operands.
#[derive(Debug, Clone)]
pub struct ConfigRequestVO {
    /// The operation to dispatch.
    pub operation: ConfigOperationVO,
    /// The configuration key to read or write.
    pub key: Option<ConfigKeyVO>,
    /// The value to write (for Write operation).
    pub value: Option<ConfigValueVO>,
    /// Optional file path for configuration file location.
    pub config_path: Option<FilePath>,
}

impl ConfigRequestVO {
    /// Construct a read request.
    #[must_use]
    pub fn read(key: impl Into<String>, config_path: FilePath) -> Self {
        Self {
            operation: ConfigOperationVO::Read,
            key: Some(ConfigKeyVO::new(key)),
            value: None,
            config_path: Some(config_path),
        }
    }

    /// Construct a write request.
    #[must_use]
    pub fn write(
        key: impl Into<String>,
        value: impl Into<String>,
        config_path: FilePath,
    ) -> Self {
        Self {
            operation: ConfigOperationVO::Write,
            key: Some(ConfigKeyVO::new(key)),
            value: Some(ConfigValueVO::new(value)),
            config_path: Some(config_path),
        }
    }
}

/// Response envelope wrapping Configuration operation results.
#[derive(Debug, Clone)]
pub struct ConfigResponseVO {
    /// The operation performed.
    pub operation: ConfigOperationVO,
    /// The value read (for Read operation).
    pub value: Option<ConfigValueVO>,
    /// Write confirmation.
    pub write_result: Option<ConfigWriteResultVO>,
}

impl ConfigResponseVO {
    /// Construct a read response.
    #[must_use]
    pub fn read_result(value: ConfigValueVO) -> Self {
        Self {
            operation: ConfigOperationVO::Read,
            value: Some(value),
            write_result: None,
        }
    }

    /// Construct a write response.
    #[must_use]
    pub fn write_result() -> Self {
        Self {
            operation: ConfigOperationVO::Write,
            value: None,
            write_result: Some(ConfigWriteResultVO::success()),
        }
    }
}
