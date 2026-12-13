//! Cross-feature path value objects shared by scripting, compositor, and animator.

use std::fmt;

use serde::{Deserialize, Serialize};

/// Absolute path to a PSD file.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct PsdFilePathVO {
    /// Filesystem path string.
    pub value: String,
}

impl PsdFilePathVO {
    /// Create a new `PsdFilePathVO`.
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self {
            value: value.into(),
        }
    }
}

impl fmt::Display for PsdFilePathVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.value)
    }
}

/// Filesystem path where a render manifest is written.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct ManifestPathVO {
    /// Filesystem path string.
    pub value: String,
}

impl ManifestPathVO {
    /// Create a new `ManifestPathVO`.
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self {
            value: value.into(),
        }
    }
}

impl fmt::Display for ManifestPathVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.value)
    }
}
