//! Duration calculation capability for the active Scripting pipeline.

use psd_shared::taxonomy_common_vo::Duration;

use crate::contract_scripting_protocol::ITimelineCalculatorProtocol;
use crate::taxonomy_scripting_constant::{
    BRUSH_DURATION, CLIP_MASK_DURATION_SECONDS, DRAG_DURATION,
};
use crate::taxonomy_scripting_vo::RevealStyleVO;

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
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesTimelineCalculator {
    /// Create a new `CapabilitiesTimelineCalculator`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
