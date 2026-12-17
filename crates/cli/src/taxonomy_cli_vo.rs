//! Machine-readable value vocabulary for the PSD Timelapse CLI surface.

use std::fmt;

use serde::{Deserialize, Serialize};

/// Machine-readable identifiers for every CLI surface failure.
///
/// The values are the tokens the CLI prints on its prose error paths, so a human
/// reading stdout and a machine parsing the JSON envelope agree on one
/// vocabulary.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum CliErrorCode {
    /// Command syntax or arguments are invalid.
    UsageError,
    /// Unknown or unsupported CLI command was invoked.
    UnknownCommand,
    /// User-supplied path is not an existing regular file.
    MissingFile,
    /// Input validation failed at an upstream aggregate boundary.
    ValidationFailed,
    /// Generic failure that carries no more specific CLI identifier.
    ExecutionFailed,
}

impl CliErrorCode {
    /// Return the canonical kebab-case token for this error code.
    #[must_use]
    pub const fn as_str(&self) -> &'static str {
        match self {
            Self::UsageError => "usage-error",
            Self::UnknownCommand => "unknown-command",
            Self::MissingFile => "missing-file",
            Self::ValidationFailed => "validation-failed",
            Self::ExecutionFailed => "execution-failed",
        }
    }
}

impl fmt::Display for CliErrorCode {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

/// Inner error object inside [`CliErrorEnvelope`].
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct CliErrorDetailVO {
    /// Machine-readable error code (`CliErrorCode` or `SystemErrorCode` token).
    pub code: String,
    /// Human-readable error message.
    pub message: String,
    /// Optional pipeline stage where the failure occurred.
    pub stage: Option<String>,
}

/// Deterministic JSON error envelope emitted when JSON mode is requested.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct CliErrorEnvelope {
    /// Always `false` for error envelopes.
    pub ok: bool,
    /// Structured error payload.
    pub error: CliErrorDetailVO,
}

/// Optional render flags passed from the CLI surface to `SystemCommand`.
///
/// Strings are owned (`Option<String>`) so callers can build options from
/// any string source without lifetime constraints (matching the Python
/// `RenderRequestVO` ownership discipline).
#[derive(Debug, Clone, Default, PartialEq, Eq)]
pub struct CliRenderOptions {
    /// Optional raster backend override (`"cpu"`, `"gpu"`, `"auto"`).
    pub raster_backend: Option<String>,
    /// Whether to export a PNG frame sequence instead of an MP4.
    pub png_sequence: bool,
    /// Optional workspace background (`"black"`, `"white"`, `"gray"`).
    pub background: Option<String>,
    /// If true, stop after EffectCraft project setup + import; skip render to MP4.
    pub no_render: bool,
}
