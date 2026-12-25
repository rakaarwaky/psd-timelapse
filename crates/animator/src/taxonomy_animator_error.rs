//! Domain error types for the PSD Timelapse Animator crate.

use psd_shared::taxonomy_common_vo::ErrorMessage;
use thiserror::Error;

/// Expand one Animator domain error struct: derives, display prefix, and
/// the shared `new` constructor. Module-private; must stay in sync with
/// the `AnimatorDomainError` variant display strings below.
///
/// The per-variant rustdoc comment is attached to the *expansion*, not the
/// invocation, so it must be emitted inside the macro body.
macro_rules! animator_struct_error {
    ($name:ident, $doc:literal, $prefix:expr) => {
        #[doc = $doc]
        #[derive(Debug, Clone, PartialEq, Eq, thiserror::Error)]
        #[error($prefix)]
        pub struct $name(pub ErrorMessage);

        impl $name {
            #[must_use]
            pub fn new(message: impl Into<ErrorMessage>) -> Self {
                Self(message.into())
            }
        }
    };
}

animator_struct_error!(
    AnimatorError,
    "Base exception for all Animator domain errors.",
    "Animator error: {0}"
);

animator_struct_error!(
    TrajectoryGenerationError,
    "Raised when calculating or interpolating a motion trajectory fails.",
    "Trajectory generation error: {0}"
);

animator_struct_error!(
    BrushPathError,
    "Raised when generating brush stroke paths or keyframes fails.",
    "Brush path error: {0}"
);

animator_struct_error!(
    DragPathError,
    "Raised when generating drag/slide motion paths fails.",
    "Drag path error: {0}"
);

animator_struct_error!(
    KeyframeInterpolationError,
    "Raised when interpolating keyframes across timeline frames fails.",
    "Keyframe interpolation error: {0}"
);

animator_struct_error!(
    AnimatorManifestError,
    "Raised when serializing or validating an Animator manifest fails.",
    "Animator manifest error: {0}"
);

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
