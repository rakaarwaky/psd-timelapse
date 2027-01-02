//! Duration and timeline calculation capability for the active Scripting pipeline.

use psd_shared::taxonomy_common_vo::{Duration, FrameRate};

use crate::contract_scripting_protocol::ITimelineCalculatorProtocol;
use crate::taxonomy_scripting_constant::{
    BRUSH_DURATION, CLIP_MASK_DURATION_SECONDS, DRAG_DURATION, INTRO_DURATION, INTRO_ZOOM_DURATION,
    OUTRO_DURATION,
};
use crate::taxonomy_scripting_entity::TimelineEntity;
use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_vo::{
    LayerClassificationVO, LayerVO, RevealStyleVO, TimelineAction, TimelineConfigVO,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Calculate sequential reveal and clip-mask durations for a layer (FR-SCRIPTING-003).
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesTimelineCalculator;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ITimelineCalculatorProtocol for CapabilitiesTimelineCalculator {
    fn calculate_duration(&self, reveal_style: RevealStyleVO) -> Duration {
        match reveal_style {
            RevealStyleVO::None => Duration::from_seconds(0.0),
            RevealStyleVO::Brush => Duration::from_seconds(BRUSH_DURATION),
            RevealStyleVO::Drag => Duration::from_seconds(DRAG_DURATION),
        }
    }

    fn calculate_clip_duration(&self, reveal_style: RevealStyleVO) -> Duration {
        match reveal_style {
            RevealStyleVO::Brush | RevealStyleVO::Drag => {
                Duration::from_seconds(CLIP_MASK_DURATION_SECONDS)
            }
            RevealStyleVO::None => Duration::from_seconds(0.0),
        }
    }

    fn build_timeline(
        &self,
        layers: &[LayerVO],
        classifications: &[LayerClassificationVO],
        config: Option<TimelineConfigVO>,
    ) -> Result<TimelineEntity, ScriptingError> {
        let resolved_config = config.unwrap_or_default();
        // Sort layers together with their positionally-aligned classifications
        // so a reordering never assigns another layer's reveal style/duration
        // (BE-S3-009). The public protocol accepts arbitrary input order.
        let mut paired: Vec<(LayerVO, LayerClassificationVO)> = layers
            .iter()
            .cloned()
            .zip(classifications.iter().cloned())
            .collect();
        paired.sort_by_key(|(layer, _)| layer.z_layer.rank());

        let mut actions = Vec::with_capacity(paired.len());
        let has_animated = classifications
            .iter()
            .any(|c| c.reveal_style != RevealStyleVO::None);
        let mut current_time = if has_animated {
            INTRO_DURATION + INTRO_ZOOM_DURATION
        } else {
            0.0
        };

        for (layer, classification) in paired.iter() {
            let mut duration = 0.0;
            let mut clip_duration = 0.0;
            if classification.reveal_style != RevealStyleVO::None {
                duration = self.calculate_duration(classification.reveal_style).seconds;
                clip_duration = self
                    .calculate_clip_duration(classification.reveal_style)
                    .seconds;
            }

            actions.push(TimelineAction {
                layer_id: layer.layer_id.value.clone(),
                start_time: current_time,
                duration,
                reveal_style: classification.reveal_style,
                motion: classification.motion.clone(),
                source_direction: classification.source_direction,
                clip_duration,
            });

            current_time += duration + clip_duration;
            if duration > 0.0 {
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

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesTimelineCalculator {
    /// Create a new `CapabilitiesTimelineCalculator`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
