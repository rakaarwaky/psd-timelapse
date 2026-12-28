//! Timestamp formatting for manifest output files.

use chrono::Utc;

/// Timestamp format for manifest files: `20261228_105106`.
pub const MANIFEST_TIMESTAMP_FORMAT: &str = "%Y%m%d_%H%M%S";

/// Return the current UTC time formatted with `MANIFEST_TIMESTAMP_FORMAT`.
#[must_use]
pub fn manifest_timestamp() -> String {
    Utc::now().format(MANIFEST_TIMESTAMP_FORMAT).to_string()
}
