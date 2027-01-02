//! Domain error types for the Compositor feature.
//!
//! `CompositorDomainError` is the unified enum: it wraps the payload types
//! (`CompositorError`, `RunReservationError`, `SceneAssemblyError`, and
//! `PipelineCancelledError`) via `From`, plus plain `Io`/`Validation` string
//! variants. The standalone `EffectcraftError` enum is mapped into `Io`/
//! `Validation` at the EffectCraft protocol boundary, not wrapped as a variant.

use psd_shared::taxonomy_common_vo::ErrorMessage;
use thiserror::Error;

/// Base exception for all Compositor domain errors.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Compositor error: {0}")]
pub struct CompositorError(pub ErrorMessage);

impl CompositorError {
    /// Construct a new error with `message`.
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Raised when a second video asks for the one reservation a run may hold.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Run reservation error: {0}")]
pub struct RunReservationError(pub ErrorMessage);

impl RunReservationError {
    /// Construct a new error with `message`.
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Raised when assembling scene layout, visual layers, or scene graph fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Scene assembly error: {0}")]
pub struct SceneAssemblyError(pub ErrorMessage);

impl SceneAssemblyError {
    /// Construct a new error with `message`.
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Unified error enum for Compositor crate operations.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum CompositorDomainError {
    /// General compositor domain error.
    #[error(transparent)]
    Compositor(#[from] CompositorError),
    /// Run reservation error.
    #[error(transparent)]
    RunReservation(#[from] RunReservationError),
    /// Scene assembly error.
    #[error(transparent)]
    SceneAssembly(#[from] SceneAssemblyError),
    /// Pipeline cancellation error.
    #[error("Pipeline cancelled: {0}")]
    PipelineCancelled(#[from] psd_shared::taxonomy_pipeline_state_error::PipelineCancelledError),
    /// Filesystem or I/O error.
    #[error("IO error: {0}")]
    Io(String),
    /// Request or input validation error.
    #[error("Validation error: {0}")]
    Validation(String),
}

impl From<ErrorMessage> for CompositorDomainError {
    fn from(msg: ErrorMessage) -> Self {
        Self::Compositor(CompositorError(msg))
    }
}

impl From<&str> for CompositorDomainError {
    fn from(s: &str) -> Self {
        Self::Compositor(CompositorError(ErrorMessage::new(s)))
    }
}

impl From<String> for CompositorDomainError {
    fn from(s: String) -> Self {
        Self::Compositor(CompositorError(ErrorMessage::new(s)))
    }
}

impl From<std::io::Error> for CompositorDomainError {
    fn from(err: std::io::Error) -> Self {
        Self::Io(err.to_string())
    }
}

impl From<serde_json::Error> for CompositorDomainError {
    fn from(err: serde_json::Error) -> Self {
        Self::Validation(err.to_string())
    }
}

/// Map transport failures to the compositor domain error at the protocol
/// boundary. `Spawn`/`Io` become `Io`; everything else becomes `Validation`.
impl From<EffectcraftError> for CompositorDomainError {
    fn from(e: EffectcraftError) -> Self {
        match e {
            EffectcraftError::Spawn(err) if err.kind() == std::io::ErrorKind::NotFound => {
                CompositorDomainError::Io(
                    crate::taxonomy_compositor_constant::EFFECTCRAFT_CLI_NOT_FOUND.to_owned(),
                )
            }
            EffectcraftError::Spawn(err) | EffectcraftError::Io(err) => {
                CompositorDomainError::Io(err.to_string())
            }
            other => CompositorDomainError::Validation(other.to_string()),
        }
    }
}

/// Effect type unifying McpStdio and test-transport failures.
///
/// Carries infrastructure payloads (`io::Error`, `serde_json::Error`,
/// `String`). Mapped to `CompositorDomainError` at the protocol
/// boundary. `Spawn`/`Io` from McpStdio pipes; `Mcp`/`Timeout` from
/// the JSON-RPC loop; `NotConnected`
/// when a command runs before `connect`.
#[derive(Debug, thiserror::Error)]
pub enum EffectcraftError {
    #[error("spawn failed: {0}")]
    Spawn(std::io::Error),
    #[error("transport not connected")]
    NotConnected,
    #[error("MCP error: {0}")]
    Mcp(String),
    #[error("JSON parse: {0}")]
    Json(serde_json::Error),
    #[error("IO: {0}")]
    Io(std::io::Error),
    #[error("{0}")]
    Timeout(String),
}
