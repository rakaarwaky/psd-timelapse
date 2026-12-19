//! Domain state, config, and progress values for one sequential PSD-to-MP4 render.

use std::fmt;
use std::str::FromStr;

use serde::{Deserialize, Serialize};

use crate::taxonomy_common_constant::{
    DEFAULT_ENCODER_PRESET, DEFAULT_HEIGHT, DEFAULT_VIDEO_CODEC, DEFAULT_WIDTH,
};

/// Ordered stages exposed by the local render controller.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum PipelineStage {
    /// No active job.
    #[default]
    Idle,
    /// Job accepted and awaiting worker pickup.
    Queued,
    /// Input PSD and configuration validation.
    Validating,
    /// Scripting manifest planning.
    Planning,
    /// Animator trajectory generation.
    Animating,
    /// Compositor frame synthesis.
    Compositing,
    /// Video encoding and MP4 muxing.
    Encoding,
    /// Terminal success state.
    Completed,
    /// Terminal failure state.
    Failed,
    /// Terminal cancellation state.
    Cancelled,
}

impl PipelineStage {
    /// Return the canonical lowercase stage identifier.
    #[must_use]
    pub const fn as_str(&self) -> &'static str {
        match self {
            Self::Idle => "idle",
            Self::Queued => "queued",
            Self::Validating => "validating",
            Self::Planning => "planning",
            Self::Animating => "animating",
            Self::Compositing => "compositing",
            Self::Encoding => "encoding",
            Self::Completed => "completed",
            Self::Failed => "failed",
            Self::Cancelled => "cancelled",
        }
    }

    /// Return `true` when this stage represents a terminal job state.
    #[must_use]
    pub const fn is_terminal(&self) -> bool {
        matches!(self, Self::Completed | Self::Failed | Self::Cancelled)
    }
}

impl fmt::Display for PipelineStage {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

impl FromStr for PipelineStage {
    type Err = String;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        match s.trim().to_ascii_lowercase().as_str() {
            "idle" => Ok(Self::Idle),
            "queued" => Ok(Self::Queued),
            "validating" => Ok(Self::Validating),
            "planning" => Ok(Self::Planning),
            "animating" => Ok(Self::Animating),
            "compositing" => Ok(Self::Compositing),
            "encoding" => Ok(Self::Encoding),
            "completed" => Ok(Self::Completed),
            "failed" => Ok(Self::Failed),
            "cancelled" => Ok(Self::Cancelled),
            other => Err(format!("unknown pipeline stage: {other}")),
        }
    }
}

/// Progress snapshot for dashboard and API consumers.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct PipelineProgress {
    /// Active pipeline stage.
    pub stage: PipelineStage,
    /// Completed unit count within the current stage.
    pub current: u64,
    /// Total unit count within the current stage.
    pub total: u64,
    /// Human-readable status message.
    pub message: String,
}

impl PipelineProgress {
    /// Construct a new `PipelineProgress` snapshot.
    #[must_use]
    pub fn new(stage: PipelineStage, current: u64, total: u64, message: impl Into<String>) -> Self {
        Self {
            stage,
            current,
            total,
            message: message.into(),
        }
    }

    /// Return bounded progress percentage in `[0.0, 100.0]` for the current stage.
    #[must_use]
    pub fn percent(&self) -> f64 {
        if self.total == 0 {
            return 0.0;
        }
        let ratio = (self.current as f64) / (self.total as f64) * 100.0;
        ratio.clamp(0.0, 100.0)
    }
}

/// Canonical P0 render settings.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
#[serde(default)]
pub struct PsdToMp4Config {
    /// Output video width in pixels.
    pub width: u32,
    /// Output video height in pixels.
    pub height: u32,
    /// Constant rate factor for H.264 encoding.
    pub crf: u8,
    /// Encoder speed preset name.
    pub preset: String,
    /// Video codec identifier.
    pub codec: String,
    /// When `true`, emit a PNG frame sequence alongside or instead of MP4.
    pub png_sequence: bool,
}

impl Default for PsdToMp4Config {
    fn default() -> Self {
        Self {
            width: DEFAULT_WIDTH,
            height: DEFAULT_HEIGHT,
            crf: 18,
            preset: String::from(DEFAULT_ENCODER_PRESET),
            codec: String::from(DEFAULT_VIDEO_CODEC),
            png_sequence: false,
        }
    }
}
