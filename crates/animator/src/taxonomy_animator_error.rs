//! Domain error types for the PSD Timelapse Animator crate.
//!
//! Each domain exception is a structured enum: a generic [`ErrorMessage`]
//! variant keeps human-readable passthrough messages, while contextual
//! variants carry typed value objects (path, layer id, frame, bounds) plus
//! the IO failure reason so callers and logs can match on structured fields
//! instead of grepping message text.

use psd_shared::taxonomy_common_vo::{ErrorMessage, FilePath, Rect2D};
use thiserror::Error;

use crate::taxonomy_animator_vo::FrameNumber;

/// Base exception for all Animator domain errors.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum AnimatorError {
    /// Generic human-readable message.
    #[error("Animator error: {0}")]
    Message(ErrorMessage),
    /// A required request field was missing for the given operation.
    #[error("Animator error: {operation} requires {field}")]
    MissingField {
        /// Operation name (e.g. `read_manifest`).
        operation: ErrorMessage,
        /// Required request field (e.g. `manifest_path`).
        field: ErrorMessage,
    },
}

impl AnimatorError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self::Message(message.into())
    }

    /// Build an error naming a missing required request field.
    #[must_use]
    pub fn missing_field(operation: &str, field: &str) -> Self {
        Self::MissingField {
            operation: ErrorMessage::new(operation),
            field: ErrorMessage::new(field),
        }
    }
}

/// Raised when calculating or interpolating a motion trajectory fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum TrajectoryGenerationError {
    /// Generic human-readable message.
    #[error("Trajectory generation error: {0}")]
    Message(ErrorMessage),
    /// A frame outside the trajectory's range was requested.
    #[error("Trajectory generation error: layer {layer_id} has no trajectory at frame {frame}")]
    FrameOutOfRange {
        /// Layer the trajectory belonged to.
        layer_id: ErrorMessage,
        /// Offending frame index.
        frame: FrameNumber,
    },
}

impl TrajectoryGenerationError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self::Message(message.into())
    }

    /// Build an out-of-range-frame error.
    #[must_use]
    pub fn frame_out_of_range(layer_id: &str, frame: FrameNumber) -> Self {
        Self::FrameOutOfRange {
            layer_id: ErrorMessage::new(layer_id),
            frame,
        }
    }
}

/// Raised when generating brush stroke paths or keyframes fails.
///
/// `Eq` is intentionally not derived: the bounds variant carries `Rect2D`
/// (`f64` fields).
#[derive(Debug, Clone, PartialEq, Error)]
pub enum BrushPathError {
    /// Generic human-readable message.
    #[error("Brush path error: {0}")]
    Message(ErrorMessage),
    /// Layer bounds contain a non-finite value (NaN or infinity).
    #[error(
        "Brush path error: Unresolvable brush path: non-finite bound values \
         ({}, {}, {}, {}).",
        .bounds.x,
        .bounds.y,
        .bounds.width,
        .bounds.height
    )]
    NonFiniteBounds {
        /// Layer bounds with at least one non-finite value.
        bounds: Rect2D,
    },
    /// Layer bounds are zero or negative in at least one dimension.
    #[error(
        "Brush path error: Unresolvable brush path: zero-dimension bounds \
         ({}x{}); cannot determine sweep axis.",
        .bounds.width,
        .bounds.height
    )]
    ZeroDimensionBounds {
        /// Layer bounds with a zero or negative dimension.
        bounds: Rect2D,
    },
}

impl BrushPathError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self::Message(message.into())
    }

    /// Build a non-finite-bounds error.
    #[must_use]
    pub fn non_finite_bounds(bounds: Rect2D) -> Self {
        Self::NonFiniteBounds { bounds }
    }

    /// Build a zero-dimension-bounds error.
    #[must_use]
    pub fn zero_dimension_bounds(bounds: Rect2D) -> Self {
        Self::ZeroDimensionBounds { bounds }
    }
}

/// Raised when generating drag/slide motion paths fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum DragPathError {
    /// Generic human-readable message.
    #[error("Drag path error: {0}")]
    Message(ErrorMessage),
    /// The drag path references a layer that does not exist.
    #[error("Drag path error: layer {layer_id} is missing")]
    MissingLayer {
        /// Referenced layer id.
        layer_id: ErrorMessage,
    },
}

impl DragPathError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self::Message(message.into())
    }

    /// Build a missing-layer error.
    #[must_use]
    pub fn missing_layer(layer_id: &str) -> Self {
        Self::MissingLayer {
            layer_id: ErrorMessage::new(layer_id),
        }
    }
}

/// Raised when interpolating keyframes across timeline frames fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum KeyframeInterpolationError {
    /// Generic human-readable message.
    #[error("Keyframe interpolation error: {0}")]
    Message(ErrorMessage),
    /// No keyframes bracket the requested frame.
    #[error(
        "Keyframe interpolation error: layer {layer_id} has no keyframes covering frame {frame}"
    )]
    FrameOutOfRange {
        /// Layer whose keyframes were interpolated.
        layer_id: ErrorMessage,
        /// Offending frame index.
        frame: FrameNumber,
    },
}

impl KeyframeInterpolationError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self::Message(message.into())
    }

    /// Build an out-of-range-frame error.
    #[must_use]
    pub fn frame_out_of_range(layer_id: &str, frame: FrameNumber) -> Self {
        Self::FrameOutOfRange {
            layer_id: ErrorMessage::new(layer_id),
            frame,
        }
    }
}

/// Raised when serializing or validating an Animator manifest fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum AnimatorManifestError {
    /// Generic human-readable message.
    #[error("Animator manifest error: {0}")]
    Message(ErrorMessage),
    /// The scripting manifest file does not exist.
    #[error("Animator manifest error: Scripting manifest not found at {path}")]
    NotFound {
        /// Missing manifest path.
        path: FilePath,
    },
    /// Reading the scripting manifest from disk failed.
    #[error("Animator manifest error: failed to read scripting manifest '{path}': {reason}")]
    Io {
        /// Manifest path that failed to read.
        path: FilePath,
        /// IO error text.
        reason: ErrorMessage,
    },
    /// The scripting manifest is not valid JSON.
    #[error("Animator manifest error: Scripting manifest is not valid JSON: {path} ({reason})")]
    InvalidJson {
        /// Manifest path.
        path: FilePath,
        /// JSON parse error text.
        reason: ErrorMessage,
    },
    /// The scripting manifest does not match the expected schema.
    #[error("Animator manifest error: Scripting manifest schema mismatch in {path}: {detail}")]
    SchemaMismatch {
        /// Manifest path.
        path: FilePath,
        /// Schema mismatch detail (missing field, wrong type, ...).
        detail: ErrorMessage,
    },
    /// Creating the sidecar manifest output directory failed.
    #[error(
        "Animator manifest error: failed to create {sidecar} manifest directory '{path}': {reason}"
    )]
    CreateDirFailed {
        /// Sidecar name (`camera`, `brush`, `drag`).
        sidecar: ErrorMessage,
        /// Directory that failed to create.
        path: FilePath,
        /// IO error text.
        reason: ErrorMessage,
    },
    /// Writing the sidecar manifest file failed.
    #[error("Animator manifest error: failed to write {sidecar} manifest '{path}': {reason}")]
    WriteFailed {
        /// Sidecar name (`camera`, `brush`, `drag`).
        sidecar: ErrorMessage,
        /// File that failed to write.
        path: FilePath,
        /// IO error text.
        reason: ErrorMessage,
    },
}

impl AnimatorManifestError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self::Message(message.into())
    }

    /// Build a not-found error for a manifest path.
    #[must_use]
    pub fn not_found(path: &str) -> Self {
        Self::NotFound {
            path: FilePath::new(path),
        }
    }

    /// Build a read-failure error for a manifest path.
    #[must_use]
    pub fn io(path: &str, reason: &str) -> Self {
        Self::Io {
            path: FilePath::new(path),
            reason: ErrorMessage::new(reason),
        }
    }

    /// Build an invalid-JSON error for a manifest path.
    #[must_use]
    pub fn invalid_json(path: &str, reason: &str) -> Self {
        Self::InvalidJson {
            path: FilePath::new(path),
            reason: ErrorMessage::new(reason),
        }
    }

    /// Build a schema-mismatch error for a manifest path.
    #[must_use]
    pub fn schema_mismatch(path: &str, detail: &str) -> Self {
        Self::SchemaMismatch {
            path: FilePath::new(path),
            detail: ErrorMessage::new(detail),
        }
    }

    /// Build a directory-creation failure for a sidecar manifest.
    #[must_use]
    pub fn create_dir_failed(sidecar: &str, path: &str, reason: &str) -> Self {
        Self::CreateDirFailed {
            sidecar: ErrorMessage::new(sidecar),
            path: FilePath::new(path),
            reason: ErrorMessage::new(reason),
        }
    }

    /// Build a write failure for a sidecar manifest file.
    #[must_use]
    pub fn write_failed(sidecar: &str, path: &str, reason: &str) -> Self {
        Self::WriteFailed {
            sidecar: ErrorMessage::new(sidecar),
            path: FilePath::new(path),
            reason: ErrorMessage::new(reason),
        }
    }
}

/// Raised when reading a scripting manifest fails (I/O, JSON, or schema).
///
/// The error variants now carry structured context (`NotFound`/`Io`/
/// `InvalidJson`/`SchemaMismatch`) so callers can discriminate without
/// matching on message text.
pub type ScriptingManifestReadError = AnimatorManifestError;

/// Unified error enum for Animator crate operations.
#[derive(Debug, Clone, PartialEq, Error)]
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
        Self::Animator(AnimatorError::new(msg))
    }
}

impl From<&str> for AnimatorDomainError {
    fn from(s: &str) -> Self {
        Self::Animator(AnimatorError::new(ErrorMessage::new(s)))
    }
}

impl From<String> for AnimatorDomainError {
    fn from(s: String) -> Self {
        Self::Animator(AnimatorError::new(ErrorMessage::new(s)))
    }
}
