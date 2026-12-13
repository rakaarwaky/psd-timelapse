//! Cross-feature path value objects shared by scripting, compositor, and animator.

use std::fmt;
use std::path::{Path, PathBuf};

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

impl From<&str> for PsdFilePathVO {
    fn from(value: &str) -> Self {
        Self::new(value)
    }
}

impl From<String> for PsdFilePathVO {
    fn from(value: String) -> Self {
        Self::new(value)
    }
}

impl From<PathBuf> for PsdFilePathVO {
    fn from(value: PathBuf) -> Self {
        Self::new(value.to_string_lossy().into_owned())
    }
}

impl From<&Path> for PsdFilePathVO {
    fn from(value: &Path) -> Self {
        Self::new(value.to_string_lossy().into_owned())
    }
}

impl AsRef<Path> for PsdFilePathVO {
    fn as_ref(&self) -> &Path {
        Path::new(&self.value)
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

impl From<&str> for ManifestPathVO {
    fn from(value: &str) -> Self {
        Self::new(value)
    }
}

impl From<String> for ManifestPathVO {
    fn from(value: String) -> Self {
        Self::new(value)
    }
}

impl From<PathBuf> for ManifestPathVO {
    fn from(value: PathBuf) -> Self {
        Self::new(value.to_string_lossy().into_owned())
    }
}

impl From<&Path> for ManifestPathVO {
    fn from(value: &Path) -> Self {
        Self::new(value.to_string_lossy().into_owned())
    }
}

impl AsRef<Path> for ManifestPathVO {
    fn as_ref(&self) -> &Path {
        Path::new(&self.value)
    }
}
