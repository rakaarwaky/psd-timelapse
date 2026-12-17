//! `psd-config` — Domain error types for the Configuration feature.
//!
//! AES703: domain errors implement `std::error::Error` + `Display`,
//! store VO fields only, and expose a stable `error_id` + `error_code`
//! allocated from the Config feature block (4000–4999).

use psd_shared::taxonomy_common_vo::ErrorMessage;
use thiserror::Error;

/// Configuration domain error. Feature 4 block: 4000–4999.
///
/// Enum form matching AES703 pattern. Each variant carries an
/// `ErrorMessage` VO, not raw primitives.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum ConfigError {
    /// Configuration file could not be read.
    #[error("config file read failed: {0}")]
    FileReadFailed(ErrorMessage),

    /// Configuration file could not be written.
    #[error("config file write failed: {0}")]
    FileWriteFailed(ErrorMessage),

    /// The requested configuration key was not found.
    #[error("config key '{0}' not found")]
    KeyNotFound(ErrorMessage),

    /// The configuration key/value format is invalid.
    #[error("invalid config format: {0}")]
    InvalidFormat(ErrorMessage),
}

impl ConfigError {
    /// Construct a `FileReadFailed` error.
    #[must_use]
    pub fn file_read_failed(message: impl Into<String>) -> Self {
        Self::FileReadFailed(ErrorMessage::new(message.into()))
    }

    /// Construct a `FileWriteFailed` error.
    #[must_use]
    pub fn file_write_failed(message: impl Into<String>) -> Self {
        Self::FileWriteFailed(ErrorMessage::new(message.into()))
    }

    /// Construct a `KeyNotFound` error.
    #[must_use]
    pub fn key_not_found(key: impl Into<String>) -> Self {
        Self::KeyNotFound(ErrorMessage::new(key.into()))
    }

    /// Construct an `InvalidFormat` error.
    #[must_use]
    pub fn invalid_format(message: impl Into<String>) -> Self {
        Self::InvalidFormat(ErrorMessage::new(message.into()))
    }

    /// Stable numeric id. Callers branch on this, never on the message.
    /// Allocated from feature 4 block (4000–4999).
    #[must_use]
    pub fn error_id(&self) -> u32 {
        match self {
            Self::FileReadFailed(_) => 4000,
            Self::FileWriteFailed(_) => 4001,
            Self::KeyNotFound(_) => 4002,
            Self::InvalidFormat(_) => 4003,
        }
    }

    /// Stable machine-readable name. Callers branch on this, never on the message.
    #[must_use]
    pub fn error_code(&self) -> &'static str {
        match self {
            Self::FileReadFailed(_) => "CONFIG_FILE_READ_FAILED",
            Self::FileWriteFailed(_) => "CONFIG_FILE_WRITE_FAILED",
            Self::KeyNotFound(_) => "CONFIG_KEY_NOT_FOUND",
            Self::InvalidFormat(_) => "CONFIG_INVALID_FORMAT",
        }
    }

    /// Human-readable description derived from the error id, code, and VOs.
    #[must_use]
    pub fn message(&self) -> String {
        format!("{} {}: {}", self.error_id(), self.error_code(), self)
    }
}

impl From<ErrorMessage> for ConfigError {
    fn from(value: ErrorMessage) -> Self {
        Self::InvalidFormat(value)
    }
}

impl From<&str> for ConfigError {
    fn from(value: &str) -> Self {
        Self::InvalidFormat(ErrorMessage::new(value))
    }
}

impl From<String> for ConfigError {
    fn from(value: String) -> Self {
        Self::InvalidFormat(ErrorMessage::new(value))
    }
}
