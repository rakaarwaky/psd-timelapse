//! Domain error types for the PSD Timelapse Animator crate.

use psd_shared::taxonomy_common_vo::ErrorMessage;
use thiserror::Error;

/// Base exception for all Animator domain errors.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Animator error: {0}")]
pub struct AnimatorError(pub ErrorMessage);

impl AnimatorError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Raised when calculating or interpolating a motion trajectory fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Trajectory generation error: {0}")]
pub struct TrajectoryGenerationError(pub ErrorMessage);

impl TrajectoryGenerationError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Raised when generating brush stroke paths or keyframes fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Brush path error: {0}")]
pub struct BrushPathError(pub ErrorMessage);

impl BrushPathError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Raised when generating drag/slide motion paths fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Drag path error: {0}")]
pub struct DragPathError(pub ErrorMessage);

impl DragPathError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Raised when interpolating keyframes across timeline frames fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Keyframe interpolation error: {0}")]
pub struct KeyframeInterpolationError(pub ErrorMessage);

impl KeyframeInterpolationError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Raised when serializing or validating an Animator manifest fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Animator manifest error: {0}")]
pub struct AnimatorManifestError(pub ErrorMessage);

impl AnimatorManifestError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Raised when reading a scripting manifest fails (I/O, JSON, or schema).
///
/// Read-failure errors carry the `read:` message prefix so stderr grepping
/// can distinguish a lookup/read failure from an output/write failure
/// (review S12). The enum variant stays `AnimatorManifest` for
/// backward-compatible variant matching; message text is the discriminator.
pub type ScriptingManifestReadError = AnimatorManifestError;

/// Unified error enum for Animator crate operations.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum AnimatorDomainError {
    #[error("Animator error: {0}")]
    Animator(#[from] AnimatorError),
    #[error("Trajectory generation error: {0}")]
    TrajectoryGeneration(#[from] TrajectoryGenerationError),
    #[error("Brush path error: {0}")]
    BrushPath(#[from] BrushPathError),
    #[error("Drag path error: {0}")]
    DragPath(#[from] DragPathError),
    #[error("Keyframe interpolation error: {0}")]
    KeyframeInterpolation(#[from] KeyframeInterpolationError),
    #[error("Animator manifest error: {0}")]
    AnimatorManifest(#[from] AnimatorManifestError),
}

impl From<ErrorMessage> for AnimatorDomainError {
    fn from(msg: ErrorMessage) -> Self {
        Self::Animator(AnimatorError(msg))
    }
}

impl From<&str> for AnimatorDomainError {
    fn from(s: &str) -> Self {
        Self::Animator(AnimatorError(ErrorMessage::new(s)))
    }
}

impl From<String> for AnimatorDomainError {
    fn from(s: String) -> Self {
        Self::Animator(AnimatorError(ErrorMessage::new(s)))
    }
}
