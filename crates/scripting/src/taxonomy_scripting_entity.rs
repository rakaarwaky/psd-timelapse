//! Domain entity for the sequential scripting timeline.

use psd_shared::taxonomy_common_vo::{Duration, FrameRate};
use serde::{Deserialize, Serialize};

use crate::taxonomy_scripting_constant::DEFAULT_FPS;
use crate::taxonomy_scripting_vo::TimelineAction;

/// The central entity representing an animated timeline sequence.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct TimelineEntity {
    frame_rate: FrameRate,
    duration: Duration,
    actions: Vec<TimelineAction>,
}

impl TimelineEntity {
    /// Construct a `TimelineEntity`.
    #[must_use]
    pub fn new(
        frame_rate: Option<FrameRate>,
        duration: Option<Duration>,
        actions: impl IntoIterator<Item = TimelineAction>,
    ) -> Self {
        Self {
            frame_rate: frame_rate.unwrap_or_else(|| FrameRate::new(DEFAULT_FPS)),
            duration: duration.unwrap_or_else(|| Duration::from_seconds(0.0)),
            actions: actions.into_iter().collect(),
        }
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

    /// Return the ordered timeline actions slice.
    #[must_use]
    pub fn actions(&self) -> &[TimelineAction] {
        &self.actions
    }

    /// Calculate the complete length based on the action boundaries.
    #[must_use]
    pub fn total_duration(&self) -> f64 {
        self.actions
            .iter()
            .map(|action| action.start_time + action.duration + action.clip_duration)
            .fold(0.0_f64, f64::max)
    }
}

impl Default for TimelineEntity {
    fn default() -> Self {
        Self::new(None, None, Vec::new())
    }
}
