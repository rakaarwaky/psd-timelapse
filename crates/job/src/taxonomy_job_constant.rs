//! `psd-job` — Compile-time constants for the Job feature.
//!
//! AES706: constants files must contain only `pub const` literal values.

/// Default progress percentage when no telemetry is available.
pub const JOB_PROGRESS_DEFAULT: u8 = 0;

/// Maximum progress percentage.
pub const JOB_PROGRESS_MAX: u8 = 100;

/// Maximum number of jobs tracked in the in-memory registry before eviction.
pub const JOB_REGISTRY_MAX_SIZE: usize = 128;

/// Feature error-id block start (Job is the 5th workspace member).
pub const JOB_ERROR_BLOCK_START: u32 = 5000;
