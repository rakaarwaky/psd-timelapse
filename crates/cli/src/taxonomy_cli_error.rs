//! `psd-cli` — CLI error taxonomy.
//!
//! AES703: domain errors carry VO fields, implement `std::error::Error` + `Display`.
//! AES202: imports shared taxonomy `ErrorMessage` VO (mandatory for taxonomy scope).

use thiserror::Error;

use psd_shared::taxonomy_common_vo::ErrorMessage;

/// CLI surface error, not propagated to the domain layer.
#[derive(Debug, Error, Clone, PartialEq, Eq)]
pub enum CliError {
    /// No verb provided (e.g. `job` with no subcommand).
    #[error("missing verb: expected run|render|list|status|cancel")]
    MissingVerb,

    /// `run` verb with no input path.
    #[error("missing input path: `job run <input.psd>`")]
    MissingInputPath,

    /// `render`, `status`, or `cancel` verb with no job id.
    #[error("missing job id: `job render <id>` / `job status <id>` / `job cancel <id>`")]
    MissingJobId,

    /// Job id is not a valid UUID.
    #[error("invalid job id (expected UUID): {0}")]
    InvalidJobId(ErrorMessage),

    /// Unknown verb.
    #[error("unknown verb: {0} (expected run|render|list|status|cancel)")]
    UnknownVerb(ErrorMessage),

    /// Invalid flag or argument value for a subcommand.
    #[error("{0}")]
    InvalidArgument(ErrorMessage),

    /// `run` verb with `--help`/`-h`: print usage and exit 0.
    #[error("usage requested")]
    PrintUsage,
}

/// Failure modes of the shared `--flag value` / `--flag=value` parser.
#[derive(Debug, Error, Clone, PartialEq, Eq)]
pub enum FlagValueError {
    /// The flag was not followed by a value, or given an empty `--flag=` value.
    #[error("missing value for {0}")]
    MissingValue(ErrorMessage),

    /// The same flag was supplied more than once.
    #[error("duplicate {0} flag")]
    Duplicate(ErrorMessage),
}
