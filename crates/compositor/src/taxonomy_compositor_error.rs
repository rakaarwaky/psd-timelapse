//! Domain error types for the Compositor feature.
//!
//! Mirrors `modules/compositor/src/taxonomy_compositor_error.py`. Each Python
//! exception class maps to a newtype carrying a `psd_shared::ErrorMessage`,
//! with `CompositorDomainError` as the unified enum — the same two-level shape
//! as the `psd-animator` taxonomy.

use psd_shared::taxonomy_common_vo::ErrorMessage;
use thiserror::Error;

/// Base exception for all Compositor domain errors.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Compositor error: {0}")]
pub struct CompositorError(pub ErrorMessage);

impl CompositorError {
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
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Raised when camera 3D projection, raycasting, or view frustum fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Camera projection error: {0}")]
pub struct CameraProjectionError(pub ErrorMessage);

impl CameraProjectionError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Raised when mockup base layers, safe-areas, or displacements fail.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Mockup layer error: {0}")]
pub struct MockupLayerError(pub ErrorMessage);

impl MockupLayerError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Raised when alpha compositing, PIL rendering, or layer blending fails.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Frame composition error: {0}")]
pub struct FrameCompositionError(pub ErrorMessage);

impl FrameCompositionError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Raised when decoded PSD root layers would exceed the scene byte budget.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
#[error("Psd extraction budget error: {0}")]
pub struct PsdExtractionBudgetError(pub ErrorMessage);

impl PsdExtractionBudgetError {
    #[must_use]
    pub fn new(message: impl Into<ErrorMessage>) -> Self {
        Self(message.into())
    }
}

/// Unified error enum for Compositor crate operations.
#[derive(Debug, Clone, PartialEq, Eq, Error)]
pub enum CompositorDomainError {
    #[error("Compositor error: {0}")]
    Compositor(#[from] CompositorError),
    #[error("Run reservation error: {0}")]
    RunReservation(#[from] RunReservationError),
    #[error("Scene assembly error: {0}")]
    SceneAssembly(#[from] SceneAssemblyError),
    #[error("Camera projection error: {0}")]
    CameraProjection(#[from] CameraProjectionError),
    #[error("Mockup layer error: {0}")]
    MockupLayer(#[from] MockupLayerError),
    #[error("Frame composition error: {0}")]
    FrameComposition(#[from] FrameCompositionError),
    #[error("Psd extraction budget error: {0}")]
    PsdExtractionBudget(#[from] PsdExtractionBudgetError),
    #[error("Pipeline cancelled: {0}")]
    PipelineCancelled(#[from] psd_shared::taxonomy_pipeline_state_error::PipelineCancelledError),
    #[error("IO error: {0}")]
    Io(String),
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
