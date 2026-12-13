//! Domain entity for the sequential scripting timeline.

use psd_shared::taxonomy_common_vo::{Duration, FrameRate};
use serde::{Deserialize, Serialize};

use crate::taxonomy_scripting_constant::DEFAULT_FPS;
use crate::taxonomy_scripting_vo::{TimelineAction, TimelineActionsVO, TimelineIdVO};

/// The central entity representing an animated timeline sequence.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct TimelineEntity {
    timeline_id: TimelineIdVO,
    frame_rate: FrameRate,
    duration: Duration,
    actions: TimelineActionsVO,
}

impl TimelineEntity {
    /// Construct a `TimelineEntity`.
    #[must_use]
    pub fn new(
        timeline_id: Option<TimelineIdVO>,
        frame_rate: Option<FrameRate>,
        duration: Option<Duration>,
        actions: impl IntoIterator<Item = TimelineAction>,
    ) -> Self {
        Self {
            timeline_id: timeline_id.unwrap_or_default(),
            frame_rate: frame_rate.unwrap_or_else(|| FrameRate::new(DEFAULT_FPS)),
            duration: duration.unwrap_or_else(|| Duration::from_seconds(0.0)),
            actions: TimelineActionsVO::from_iter_actions(actions),
        }
    }

    /// Return the stable timeline identifier value.
    #[must_use]
    pub fn timeline_id(&self) -> &str {
        &self.timeline_id.value
    }

    /// Return the configured frames per second.
    #[must_use]
    pub const fn frame_rate(&self) -> f64 {
        self.frame_rate.fps
    }

    /// Return the configured timeline duration in seconds.
    #[must_use]
    pub const fn duration(&self) -> f64 {
        self.duration.seconds
    }

    /// Return the ordered timeline action collection.
    #[must_use]
    pub const fn actions(&self) -> &TimelineActionsVO {
        &self.actions
    }

    /// Calculate the complete length based on the action boundaries.
    #[must_use]
    pub fn total_duration(&self) -> f64 {
        self.actions
            .as_slice()
            .iter()
            .map(|action| action.start_time + action.duration + action.clip_duration)
            .fold(0.0_f64, f64::max)
    }
}

impl Default for TimelineEntity {
    fn default() -> Self {
        Self::new(None, None, None, Vec::new())
    }
}
