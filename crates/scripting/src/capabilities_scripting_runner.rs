//! Scripting capability implementing the `IScriptingProtocol` seam.
//!
//! Owns the per-stage verb implementations (parse, validate, classify,
//! timeline, manifest, orchestrate) that `ScriptingOrchestrator::execute`
//! delegates to. Wires sibling capabilities strictly through protocol trait
//! objects (AES201 #8: no capability-to-capability imports within the crate).

use std::collections::HashMap;
use std::str::FromStr;
use std::sync::Arc;

use psd_shared::taxonomy_common_vo::{Duration, FrameRate};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};

use crate::contract_scripting_protocol::{
    ILayerClassifierProtocol, IManifestWriterProtocol, IPsdInputProtocol, IScriptingProtocol,
    ITimelineCalculatorProtocol,
};
use crate::taxonomy_scripting_constant::{INTRO_DURATION, INTRO_ZOOM_DURATION, OUTRO_DURATION};
use crate::taxonomy_scripting_entity::TimelineEntity;
use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_vo::{
    LayerClassificationVO, LayerVO, ManifestContextVO, MotionAxis, PsdInfoVO, RevealStyleVO,
    StageProgressCallback, TimelineAction, TimelineConfigVO,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Per-stage Scripting verbs: parse, validate, classify, sequence, and manifest.
pub struct ScriptingCapability {
    psd_adapter: Arc<dyn IPsdInputProtocol>,
    layer_classifier: Arc<dyn ILayerClassifierProtocol>,
    timeline_calculator: Arc<dyn ITimelineCalculatorProtocol>,
    manifest_writer: Arc<dyn IManifestWriterProtocol>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IScriptingProtocol for ScriptingCapability {
    fn parse_psd(&self, file_path: &PsdFilePathVO) -> Result<Vec<LayerVO>, ScriptingError> {
        self.psd_adapter.load_psd_for_input(file_path)
    }

    fn validate_psd(&self, file_path: &PsdFilePathVO) -> Result<PsdInfoVO, ScriptingError> {
        self.psd_adapter.validate_psd(file_path)?;
        let info = self.psd_adapter.get_psd_info(file_path)?;
        if !info.has_layers {
            return Err(ScriptingError::psd_validation(format!(
                "PSD contains no usable layers: {}",
                file_path.value
            )));
        }
        Ok(info)
    }

    fn classify_layers(
        &self,
        layers: &[LayerVO],
    ) -> Result<Vec<LayerClassificationVO>, ScriptingError> {
        let mut last_source: HashMap<MotionAxis, String> = HashMap::new();
        let mut results = Vec::with_capacity(layers.len());

        for layer in layers {
            let mut classification = self.layer_classifier.classify_layer(layer);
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
            classification.source_direction =
                self.resolve_source_direction(&classification, layer, axis, &mut last_source);
            results.push(classification);
        }

        Ok(results)
    }

    fn generate_timeline(
        &self,
        layers: &[LayerVO],
        config: Option<TimelineConfigVO>,
    ) -> Result<TimelineEntity, ScriptingError> {
        let resolved_config = config.unwrap_or_default();
        let mut ordered_layers: Vec<LayerVO> = layers.to_vec();
        // Rust's slice::sort_by_key is stable, matching Python's Timsort.
        ordered_layers.sort_by_key(|layer| layer.z_layer.rank());

        let classifications = self.classify_layers(&ordered_layers)?;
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
                    .timeline_calculator
                    .calculate_duration(classification.reveal_style)
                    .seconds;
                clip_duration = self
                    .timeline_calculator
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

    fn generate_manifest(
        &self,
        timeline: &TimelineEntity,
        context: &ManifestContextVO,
        output_path: Option<&ManifestPathVO>,
        psd_path: Option<&PsdFilePathVO>,
    ) -> Result<ManifestPathVO, ScriptingError> {
        let resolved_psd_path = psd_path.map(|path| path.value.as_str());
        let manifest = self.manifest_writer.generate_manifest(
            timeline,
            context,
            Some(FrameRate::new(timeline.frame_rate())),
            resolved_psd_path,
        )?;
        let written = self.manifest_writer.create_scripting_manifest(
            &manifest,
            output_path,
            resolved_psd_path,
        )?;
        Ok(ManifestPathVO::new(written.value))
    }

    fn orchestrate(
        &self,
        file_path: &PsdFilePathVO,
        options: Option<TimelineConfigVO>,
        output_path: Option<&ManifestPathVO>,
        stage_progress: Option<&StageProgressCallback>,
    ) -> Result<ManifestPathVO, ScriptingError> {
        let emit = |stage: &str| {
            if let Some(callback) = stage_progress {
                callback.emit(stage);
            }
        };

        emit("parse");
        let _ = self.validate_psd(file_path)?;
        let layers = self.parse_psd(file_path)?;
        emit("classify");
        emit("timeline");
        let timeline = self.generate_timeline(&layers, options)?;
        emit("manifest");

        let context = ManifestContextVO::from_layers(&layers);
        self.generate_manifest(&timeline, &context, output_path, Some(file_path))
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl ScriptingCapability {
    /// Construct a `ScriptingCapability` from its four injected subsystem protocols.
    #[must_use]
    pub fn new(
        psd_adapter: Arc<dyn IPsdInputProtocol>,
        layer_classifier: Arc<dyn ILayerClassifierProtocol>,
        timeline_calculator: Arc<dyn ITimelineCalculatorProtocol>,
        manifest_writer: Arc<dyn IManifestWriterProtocol>,
    ) -> Self {
        Self {
            psd_adapter,
            layer_classifier,
            timeline_calculator,
            manifest_writer,
        }
    }

    fn resolve_source_direction(
        &self,
        classification: &LayerClassificationVO,
        layer: &LayerVO,
        axis: MotionAxis,
        last_source: &mut HashMap<MotionAxis, String>,
    ) -> String {
        let previous = last_source.get(&axis).map(String::as_str);
        let source_direction = if !classification.source_direction.is_empty() {
            classification.source_direction.clone()
        } else {
            self.layer_classifier
                .resolve_source_direction(layer, axis, previous)
        };
        last_source.insert(axis, source_direction.clone());
        source_direction
    }
}
