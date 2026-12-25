//! Domain error types for the PSD Timelapse Scripting crate.

use psd_shared::taxonomy_common_vo::ErrorMessage;
use thiserror::Error;

/// Unified domain error enum for all Scripting operations.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum ScriptingError {
    /// Input PSD file does not exist on disk.
    #[error("PSD file not found: {0}")]
    FileNotFound(ErrorMessage),

    /// Parsing or reading a PSD binary/document failed.
    #[error("PSD parse error: {0}")]
    PsdParse(ErrorMessage),

    /// PSD dimensions, extension, layer count, or bounds failed validation.
    #[error("PSD validation error: {0}")]
    PsdValidation(ErrorMessage),

    /// Classifying a layer category, motion axis, or reveal style failed.
    #[error("layer classification error: {0}")]
    LayerClassification(ErrorMessage),

    /// Sequential timing could not be calculated for the given layers/classifications.
    #[error("timeline calculation error: {0}")]
    TimelineCalculation(ErrorMessage),

    /// Serializing or writing a Scripting manifest failed.
    #[error("scripting manifest error: {0}")]
    ScriptingManifest(ErrorMessage),

    /// Missing required operand or invalid aggregate request.
    #[error("scripting request error: {0}")]
    InvalidRequest(ErrorMessage),
}

impl ScriptingError {
    /// Construct a `FileNotFound` error.
    #[must_use]
    pub fn file_not_found(message: impl Into<ErrorMessage>) -> Self {
        Self::FileNotFound(message.into())
    }

    /// Construct a `PsdParse` error.
    #[must_use]
    pub fn psd_parse(message: impl Into<ErrorMessage>) -> Self {
        Self::PsdParse(message.into())
    }

    /// Construct a `PsdValidation` error.
    #[must_use]
    pub fn psd_validation(message: impl Into<ErrorMessage>) -> Self {
        Self::PsdValidation(message.into())
    }

    /// Construct a `LayerClassification` error.
    #[must_use]
    pub fn layer_classification(message: impl Into<ErrorMessage>) -> Self {
        Self::LayerClassification(message.into())
    }

    /// Construct a `TimelineCalculation` error.
    #[must_use]
    pub fn timeline_calculation(message: impl Into<ErrorMessage>) -> Self {
        Self::TimelineCalculation(message.into())
    }

    /// Construct a `ScriptingManifest` error.
    #[must_use]
    pub fn scripting_manifest(message: impl Into<ErrorMessage>) -> Self {
        Self::ScriptingManifest(message.into())
    }

    /// Construct an `InvalidRequest` error.
    #[must_use]
    pub fn invalid_request(message: impl Into<ErrorMessage>) -> Self {
        Self::InvalidRequest(message.into())
    }
}
