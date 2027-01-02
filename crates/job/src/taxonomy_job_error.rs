//! `psd-job` — Domain error types for the Job feature.
//!
//! AES703: domain errors implement `std::error::Error` + `Display`,
//! store VO fields only, and expose a stable `error_id` + `error_code`
//! allocated from the Job feature block (5000–5999, the 5th workspace member).

use thiserror::Error;

use psd_shared::taxonomy_common_vo::ErrorMessage;

/// Job domain error. Feature 5 block: 5000–5999.
///
/// Enum form matching AES703 pattern (like `ScriptingError` in scripting crate).
/// Each variant carries an `ErrorMessage` VO, not raw primitives.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum JobError {
    /// Generic domain error.
    #[error("Job domain: {0}")]
    Domain(ErrorMessage),

    /// Job not found by id.
    #[error("job '{0}' not found")]
    NotFound(ErrorMessage),

    /// Invalid operation requested.
    #[error("invalid operation: {0}")]
    InvalidOperation(ErrorMessage),

    /// Terminal-state violation (e.g. cancelling a completed job).
    #[error("job '{0}' is in terminal state '{1}'")]
    TerminalState(ErrorMessage, ErrorMessage),

    /// Another job is already running; sequential execution forbids a second claim.
    #[error("job queue busy: {0}")]
    QueueBusy(ErrorMessage),
}

impl JobError {
    /// Construct a `JobError` from a message (original API).
    #[must_use]
    pub fn new(message: impl Into<String>) -> Self {
        Self::Domain(ErrorMessage::new(message.into()))
    }

    /// Construct a generic domain error.
    #[must_use]
    pub fn domain(message: impl Into<String>) -> Self {
        Self::Domain(ErrorMessage::new(message.into()))
    }

    /// Construct an error for a job not found by id.
    ///
    /// Stores the bare id; the `Display` template supplies the sentence so the
    /// message is not double-wrapped (SA-S3-004).
    #[must_use]
    pub fn not_found(job_id: impl Into<String>) -> Self {
        Self::NotFound(ErrorMessage::new(job_id.into()))
    }

    /// Construct an error for an invalid operation.
    #[must_use]
    pub fn invalid_operation(message: impl Into<String>) -> Self {
        Self::InvalidOperation(ErrorMessage::new(message.into()))
    }

    /// Construct an error for a terminal-state violation.
    ///
    /// Stores the bare id and status label; the `Display` template supplies the
    /// sentence (SA-S3-004).
    #[must_use]
    pub fn terminal_state(job_id: impl Into<String>, status: impl Into<String>) -> Self {
        Self::TerminalState(
            ErrorMessage::new(job_id.into()),
            ErrorMessage::new(status.into()),
        )
    }

    /// Construct an error for a rejected render claim because another job is running.
    #[must_use]
    pub fn queue_busy(message: impl Into<String>) -> Self {
        Self::QueueBusy(ErrorMessage::new(message.into()))
    }

    /// Stable numeric id. Callers branch on this, never on the message.
    /// Allocated from feature 5 block (5000–5999).
    #[must_use]
    pub fn error_id(&self) -> u32 {
        match self {
            Self::Domain(_) => 5000,
            Self::NotFound(_) => 5001,
            Self::InvalidOperation(_) => 5002,
            Self::TerminalState(_, _) => 5003,
            Self::QueueBusy(_) => 5004,
        }
    }

    /// Stable machine-readable name. Callers branch on this, never on the message.
    #[must_use]
    pub fn error_code(&self) -> &'static str {
        match self {
            Self::Domain(_) => "JOB_DOMAIN",
            Self::NotFound(_) => "JOB_NOT_FOUND",
            Self::InvalidOperation(_) => "JOB_INVALID_OPERATION",
            Self::TerminalState(_, _) => "JOB_TERMINAL_STATE",
            Self::QueueBusy(_) => "JOB_QUEUE_BUSY",
        }
    }

    /// Human-readable description derived from the error id, code, and VOs.
    #[must_use]
    pub fn message(&self) -> String {
        format!("{} {}: {}", self.error_id(), self.error_code(), self)
    }
}

impl From<ErrorMessage> for JobError {
    fn from(value: ErrorMessage) -> Self {
        Self::Domain(value)
    }
}

impl From<&str> for JobError {
    fn from(value: &str) -> Self {
        Self::Domain(ErrorMessage::new(value.to_owned()))
    }
}

impl From<String> for JobError {
    fn from(value: String) -> Self {
        Self::Domain(ErrorMessage::new(value))
    }
}
