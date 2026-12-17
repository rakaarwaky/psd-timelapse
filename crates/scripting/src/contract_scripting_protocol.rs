//! Contract protocols for the Scripting feature.
//!
//! One file per member: every protocol trait the Scripting boundary publishes
//! lives here. `IScriptingProtocol` is the capability seam (AES402 moves every
//! per-stage verb off the single-entry-point `ScriptingAggregate::execute` onto
//! it); the remaining traits are the per-capability seams injected into
//! `ScriptingCapability` and `ScriptingOrchestrator`.

use std::collections::HashMap;
use std::str::FromStr;

use psd_shared::taxonomy_common_vo::{Duration, FilePath, FrameRate};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

use crate::taxonomy_manifest_vo::ScriptingManifest;
use crate::taxonomy_scripting_entity::TimelineEntity;
use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_vo::{
    LayerClassificationVO, LayerVO, ManifestContextVO, MotionAxis, PsdInfoVO, RevealStyleVO,
    StageProgressCallback, TimelineAction, TimelineConfigVO,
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
        previous: Option<&str>,
    ) -> String;

    /// Classify ordered layers deterministically, tracking per-axis source direction
    /// so sequential layers alternate rather than repeat the same side (FR-SCRIPTING-002).
    fn classify_layers(
        &self,
        layers: &[LayerVO],
    ) -> Result<Vec<LayerClassificationVO>, ScriptingError> {
        let mut last_source: HashMap<MotionAxis, String> = HashMap::new();
        let mut results = Vec::with_capacity(layers.len());

        for layer in layers {
            let mut classification = self.classify_layer(layer);
            if classification.reveal_style == RevealStyleVO::None {
                classification.motion.clear();
                classification.source_direction.clear();
                results.push(classification);
                continue;
            }

            if classification.motion.is_empty() {
                classification.motion = "vertical".to_owned();
            }
            let axis = MotionAxis::from_str(&classification.motion)
                .map_err(ScriptingError::layer_classification)?;
            classification.source_direction = self.resolve_source_direction(
                layer,
                axis,
                last_source.get(&axis).map(String::as_str),
            );
            last_source.insert(axis, classification.source_direction.clone());
            results.push(classification);
        }

        Ok(results)
    }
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
    ) -> Result<TimelineEntity, ScriptingError> {
        use crate::taxonomy_scripting_constant::{
            INTRO_DURATION, INTRO_ZOOM_DURATION, OUTRO_DURATION,
        };
        let resolved_config = config.unwrap_or_default();
        let mut ordered_layers: Vec<LayerVO> = layers.to_vec();
        ordered_layers.sort_by_key(|layer| layer.z_layer.rank());

        let mut actions = Vec::with_capacity(ordered_layers.len());
        let mut animated_remaining = classifications
            .iter()
            .filter(|c| c.reveal_style != RevealStyleVO::None)
            .count();
        let has_animated = animated_remaining > 0;
        let mut current_time = if has_animated {
            INTRO_DURATION + INTRO_ZOOM_DURATION
        } else {
            0.0
        };

        for (layer, classification) in ordered_layers.iter().zip(classifications.iter()) {
            let mut duration = 0.0;
            let mut clip_duration = 0.0;
            if classification.reveal_style != RevealStyleVO::None {
                duration = self
                    .calculate_duration(classification.reveal_style)
                    .seconds;
                clip_duration = self
                    .calculate_clip_duration(classification.reveal_style)
                    .seconds;
                animated_remaining = animated_remaining.saturating_sub(1);
            }

            actions.push(TimelineAction {
                layer_id: layer.layer_id.value.clone(),
                start_time: current_time,
                duration,
                reveal_style: classification.reveal_style,
                motion: classification.motion.clone(),
                source_direction: classification.source_direction.clone(),
                clip_duration,
            });

            current_time += duration + clip_duration;
            if duration > 0.0 && animated_remaining > 0 {
                current_time += resolved_config.hold_after_reveal.max(0.0);
            }
        }

        let total_duration = if has_animated {
            current_time + OUTRO_DURATION
        } else {
            INTRO_DURATION
        };

        Ok(TimelineEntity::new(
            Some(FrameRate::new(resolved_config.fps)),
            Some(Duration::from_seconds(total_duration)),
            actions,
        ))
    }
}
