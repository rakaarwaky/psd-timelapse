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
        if layers.len() != classifications.len() {
            return Err(ScriptingError::timeline_calculation(format!(
                "layer count {} != classification count {}",
                layers.len(),
                classifications.len()
            )));
        }
        let resolved_config = config.unwrap_or_default();
        // Pair each layer with its own classification in caller order BEFORE
        // sorting, then sort the pairs by z-rank (stable: same-rank layers
        // keep caller order). A positional zip-after-sort would pair the
        // wrong classification with the wrong layer when the caller's slice
        // is out of z order.
        let mut pairs: Vec<(&LayerVO, &LayerClassificationVO)> =
            layers.iter().zip(classifications.iter()).collect();
        // Stable sort_by_key on z-rank: same-rank layers keep caller order.
        pairs.sort_by_key(|(layer, _)| layer.z_layer.rank());

        let mut actions = Vec::with_capacity(pairs.len());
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

        for (layer, classification) in &pairs {
            let mut duration = 0.0;
            let mut clip_duration = 0.0;
            if classification.reveal_style != RevealStyleVO::None {
                duration = self.calculate_duration(classification.reveal_style).seconds;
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
                motion: classification.motion,
                source_direction: classification.source_direction,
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

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesTimelineCalculator {
    /// Create a new `CapabilitiesTimelineCalculator`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
