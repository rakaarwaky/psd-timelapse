//! Contract protocols for the Scripting feature.
//!
//! One file per member: every protocol trait the Scripting boundary publishes
//! lives here. `IScriptingProtocol` is the capability seam (AES402 moves every
//! per-stage verb off the single-entry-point `ScriptingAggregate::execute` onto
//! it); the remaining traits are the per-capability seams injected into
//! `ScriptingCapability` and `ScriptingOrchestrator`.

use psd_shared::taxonomy_common_vo::{Duration, FilePath, FrameRate};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

use crate::taxonomy_scripting_entity::TimelineEntity;
use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_vo::{
    LayerClassificationVO, LayerVO, ManifestContextVO, MotionAxis, PsdInfoVO, RevealStyleVO,
    ScriptingManifest, SourceDirection, StageProgressCallback, TimelineConfigVO,
};

/// Contract for extracting and classifying PSD layers (FR-SCRIPTING-002).
pub trait ILayerClassifierProtocol: Send + Sync {
    /// Classify one PSD layer as static, brush, or drag.
    fn classify_layer(&self, layer: &LayerVO) -> LayerClassificationVO;

    /// Choose a stable semantic source direction for one artwork layer.
    fn resolve_source_direction(
        &self,
        layer: &LayerVO,
        axis: MotionAxis,
        previous: Option<SourceDirection>,
    ) -> SourceDirection;

    /// Classify ordered layers deterministically, tracking per-axis source direction
    /// so sequential layers alternate rather than repeat the same side (FR-SCRIPTING-002).
    fn classify_layers(
        &self,
        layers: &[LayerVO],
    ) -> Result<Vec<LayerClassificationVO>, ScriptingError>;
}

/// Protocol for the PSD operations required by the active Scripting agent (FR-SCRIPTING-001).
pub trait IPsdInputProtocol: Send + Sync {
    /// Validate one PSD path and return an actionable error on failure.
    fn validate_psd(&self, file_path: &PsdFilePathVO) -> Result<(), ScriptingError>;

    /// Return dimensions and layer counts for one PSD.
    fn get_psd_info(&self, file_path: &PsdFilePathVO) -> Result<PsdInfoVO, ScriptingError>;

    /// Load ordered top-level layers for the active pipeline.
    fn load_psd_for_input(&self, file_path: &PsdFilePathVO)
    -> Result<Vec<LayerVO>, ScriptingError>;
}

/// Protocol for building and writing scripting manifest artifacts (FR-SCRIPTING-004).
pub trait IManifestWriterProtocol: Send + Sync {
    /// Build a scripting manifest from a timeline.
    fn generate_manifest(
        &self,
        timeline: &TimelineEntity,
        context: &ManifestContextVO,
        fps: Option<FrameRate>,
        psd_path: Option<&str>,
    ) -> Result<ScriptingManifest, ScriptingError>;

    /// Write the scripting manifest file to disk and return its written path.
    fn create_scripting_manifest(
        &self,
        manifest: &ScriptingManifest,
        output_path: Option<&ManifestPathVO>,
        psd_path: Option<&str>,
    ) -> Result<FilePath, ScriptingError>;
}

/// Per-stage verbs the Scripting aggregate dispatches onto.
pub trait IScriptingProtocol: Send + Sync {
    /// Run parse, validation, classification, timing, and manifest writing.
    fn orchestrate(
        &self,
        file_path: &PsdFilePathVO,
        options: Option<TimelineConfigVO>,
        output_path: Option<&ManifestPathVO>,
        stage_progress: Option<&StageProgressCallback>,
    ) -> Result<ManifestPathVO, ScriptingError>;
}

/// Contract for calculating sequential timing (FR-SCRIPTING-003).
pub trait ITimelineCalculatorProtocol: Send + Sync {
    /// Calculate the sequential reveal duration based on animation type.
    fn calculate_duration(&self, reveal_style: RevealStyleVO) -> Duration;

    /// Calculate the post-reveal silhouette clip duration.
    fn calculate_clip_duration(&self, reveal_style: RevealStyleVO) -> Duration;

    /// Build a complete sequential timeline from ordered layers and their classifications.
    fn build_timeline(
        &self,
        layers: &[LayerVO],
        classifications: &[LayerClassificationVO],
        config: Option<TimelineConfigVO>,
    ) -> Result<TimelineEntity, ScriptingError>;
}
