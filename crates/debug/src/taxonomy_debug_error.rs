//! Domain error types for the `psd-debug` feature crate.
//!
//! Mirrors the error surfaces raised by `modules/debug/src/` without
//! panicking across layer boundaries.

use psd_compositor::taxonomy_compositor_error::{CompositorDomainError, PsdExtractionBudgetError};
use psd_shared::taxonomy_common_constant::APP_NAME;
use psd_shared::taxonomy_common_error::DomainValidationError;
use thiserror::Error;

/// Unified error type for `psd-debug` operations.
#[derive(Debug, Error)]
pub enum DebugDomainError {
    /// Validation error (e.g. out-of-range frame index, invalid subdir, missing operand).
    #[error("{0}")]
    Validation(String),

    /// Upstream domain validation error from `psd-shared`.
    #[error(transparent)]
    SharedValidation(#[from] DomainValidationError),

    /// Upstream compositor domain error.
    #[error(transparent)]
    Compositor(#[from] CompositorDomainError),

    /// PSD extraction budget or parse error from `psd-compositor`.
    #[error(transparent)]
    PsdExtraction(#[from] PsdExtractionBudgetError),

    /// Scripting or Animator aggregate execution failure.
    #[error("Upstream stage error: {0}")]
    UpstreamStage(String),

    /// Rasterizer failure.
    #[error("Rasterization error: {0}")]
    Rasterizer(String),

    /// Filesystem or image I/O error.
    #[error("Debug I/O error: {0}")]
    Io(#[from] std::io::Error),

    /// Image encoding or decoding error.
    #[error("Debug image error: {0}")]
    Image(#[from] image::ImageError),

    /// JSON serialization or deserialization error.
    #[error("Debug JSON error: {0}")]
    Json(#[from] serde_json::Error),
}

impl DebugDomainError {
    /// Construct a validation error with a descriptive message.
    #[must_use]
    pub fn validation(message: impl Into<String>) -> Self {
        Self::Validation(message.into())
    }

    /// Return the application domain label for diagnostic logs.
    #[must_use]
    pub const fn domain_label() -> &'static str {
        APP_NAME
    }
}
