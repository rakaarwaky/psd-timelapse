//! `psd-job` — Identity and leaf value objects for the Job feature.
//!
//! AES701/AES704: identity VOs live in taxonomy so contracts, capabilities,
//! events, and the entity all share one job identifier type.

use std::fmt;

use serde::{Deserialize, Serialize};

use psd_shared::taxonomy_common_vo::Uuid as SharedUuid;

/// Identity value object for a job (leaf VO encapsulating a shared `Uuid`).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct JobId(SharedUuid);

impl JobId {
    /// Construct a `JobId` from a shared `Uuid`.
    #[must_use]
    pub const fn new(id: SharedUuid) -> Self {
        Self(id)
    }

    /// Generate a fresh random job identifier.
    #[must_use]
    pub fn generate() -> Self {
        Self(SharedUuid::new())
    }

    /// Return the inner shared `Uuid`.
    #[must_use]
    pub const fn as_shared_uuid(self) -> SharedUuid {
        self.0
    }
}

impl fmt::Display for JobId {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.0)
    }
}

/// Input PSD file path value object.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct InputPathVO(pub String);

impl InputPathVO {
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self(value.into())
    }
}

/// Output MP4 file path value object.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct OutputPathVO(pub String);

impl OutputPathVO {
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self(value.into())
    }
}

/// Error detail message value object.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct JobErrorDetailVO(pub String);

impl JobErrorDetailVO {
    #[must_use]
    pub fn new(message: impl Into<String>) -> Self {
        Self(message.into())
    }
}

/// Pipeline stage label for a job's live telemetry.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct JobStageVO(pub String);

impl JobStageVO {
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self(value.into())
    }
}

impl fmt::Display for JobStageVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

/// Wall-clock duration in seconds.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct JobDurationVO(pub f64);
