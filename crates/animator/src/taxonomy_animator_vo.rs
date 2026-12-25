//! Animator manifest value objects representing outputs.
//! Also defines the single-entry-point request/response envelopes for the
//! Animator aggregate's `execute` method (AES402).

use std::collections::HashMap;
use std::fmt;

use psd_shared::taxonomy_common_vo::Rect2D;
use serde::{Deserialize, Serialize};

/// Progress callback reporting `(done, total, layer_id)` to the caller.
pub type ProgressCallback = for<'a> fn(i64, i64, &'a str);

/// Map from layer id to native scene bounds plus RGBA image pixels.
pub type LayerImageMap = HashMap<String, ((u32, u32, u32, u32), std::sync::Arc<image::RgbaImage>)>;

/// Frame number index in timeline.
#[derive(
    Debug, Clone, Copy, Default, PartialEq, Eq, PartialOrd, Ord, Hash, Serialize, Deserialize,
)]
pub struct FrameNumber {
    pub value: i64,
}

impl std::ops::Deref for FrameNumber {
    type Target = i64;
    fn deref(&self) -> &Self::Target {
        &self.value
    }
}

impl std::ops::DerefMut for FrameNumber {
    fn deref_mut(&mut self) -> &mut Self::Target {
        &mut self.value
    }
}

impl FrameNumber {
    #[must_use]
    pub const fn new(value: i64) -> Self {
        Self { value }
    }
}

impl fmt::Display for FrameNumber {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        write!(f, "{}", self.value)
    }
}

impl From<i64> for FrameNumber {
    fn from(value: i64) -> Self {
        Self::new(value)
    }
}

/// Position and opacity keyframe for layer motion generation.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct MotionKeyframeVO {
    pub frame: i64,
    pub x: f64,
    pub y: f64,
    pub opacity: f64,
}

impl MotionKeyframeVO {
    #[must_use]
    pub fn new(frame: i64, x: f64, y: f64, opacity: f64) -> Self {
        Self {
            frame,
            x,
            y,
            opacity,
        }
    }
}

/// Brush parameters keyframe for pixel reveal animation.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct BrushKeyframeVO {
    pub frame: i64,
    pub pressure: f64,
    pub size: f64,
    pub opacity: f64,
}

impl BrushKeyframeVO {
    #[must_use]
    pub fn new(frame: i64, pressure: f64, size: f64, opacity: f64) -> Self {
        Self {
            frame,
            pressure,
            size,
            opacity,
        }
    }
}

/// Offset/position keyframe for layer drag animation.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct DragKeyframeVO {
    pub frame: i64,
    pub x: f64,
    pub y: f64,
}

impl DragKeyframeVO {
    #[must_use]
    pub fn new(frame: i64, x: f64, y: f64) -> Self {
        Self { frame, x, y }
    }
}

/// One of the 9 known source directions for deterministic layer entrance.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum SourceDirectionVariant {
    /// Enter from the top edge.
    Top,
    /// Enter from the bottom edge.
    Bottom,
    /// Enter from the left edge.
    Left,
    /// Enter from the right edge.
    Right,
    /// Start at the center (no travel).
    Center,
    /// Enter from the top-left corner.
    TopLeft,
    /// Enter from the top-right corner.
    TopRight,
    /// Enter from the bottom-left corner.
    BottomLeft,
    /// Enter from the bottom-right corner.
    BottomRight,
}

impl SourceDirectionVariant {
    /// The kebab-case wire label for this variant, matching the historical
    /// `SourceDirectionVO` string vocabulary.
    #[must_use]
    pub fn to_kebab_str(self) -> &'static str {
        match self {
            Self::Top => "top",
            Self::Bottom => "bottom",
            Self::Left => "left",
            Self::Right => "right",
            Self::Center => "center",
            Self::TopLeft => "top-left",
            Self::TopRight => "top-right",
            Self::BottomLeft => "bottom-left",
            Self::BottomRight => "bottom-right",
        }
    }
}

/// Parse a raw direction string into the validated 9-variant enum.
///
/// # Errors
///
/// Returns `Err(message)` when the trimmed, lower-cased input is not one of
/// the 9 known source direction labels.
pub fn parse_source_direction(value: &str) -> Result<SourceDirectionVariant, String> {
    let label = value.trim().to_ascii_lowercase();
    let variant = match label.as_str() {
        "top" => SourceDirectionVariant::Top,
        "bottom" => SourceDirectionVariant::Bottom,
        "left" => SourceDirectionVariant::Left,
        "right" => SourceDirectionVariant::Right,
        "center" => SourceDirectionVariant::Center,
        "top-left" => SourceDirectionVariant::TopLeft,
        "top-right" => SourceDirectionVariant::TopRight,
        "bottom-left" => SourceDirectionVariant::BottomLeft,
        "bottom-right" => SourceDirectionVariant::BottomRight,
        _ => {
            return Err(format!(
                "Invalid source direction: {label} (expected one of \
                 top, bottom, left, right, center, top-left, top-right, \
                 bottom-left, bottom-right)"
            ));
        }
    };
    Ok(variant)
}

/// Validated source edge for deterministic layer entrance.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct SourceDirectionVO {
    pub value: String,
}

impl SourceDirectionVO {
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self {
            value: value.into(),
        }
    }

    /// Construct after validating against the 9 known source directions.
    ///
    /// The resulting `value` is the variant's canonical kebab-case label;
    /// unknown labels produce `Err` instead of silently falling back to
    /// `center` (Task 6 behavior flip, plan P4).
    pub fn validated(value: &str) -> Result<Self, String> {
        let variant = parse_source_direction(value)?;
        Ok(Self::new(variant.to_kebab_str()))
    }

    /// Expose the known entrance edges for parameterized tests (review S5).
    #[must_use]
    pub fn valid_directions() -> &'static [&'static str] {
        &[
            "top",
            "bottom",
            "left",
            "right",
            "center",
            "top-left",
            "top-right",
            "bottom-left",
            "bottom-right",
        ]
    }
}

impl fmt::Display for SourceDirectionVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.value)
    }
}

/// Inclusive frame interval for one layer animation.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct FrameRangeVO {
    pub start: FrameNumber,
    pub end: FrameNumber,
}

impl FrameRangeVO {
    #[must_use]
    pub fn new(start: FrameNumber, end: FrameNumber) -> Self {
        Self { start, end }
    }
}

impl Default for FrameRangeVO {
    fn default() -> Self {
        Self {
            start: FrameNumber::new(0),
            end: FrameNumber::new(0),
        }
    }
}

/// Animation keyframes and mandatory metadata carried from Scripting.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct AnimatorLayerManifestVO {
    pub layer_id: String,
    pub name: String,
    pub animation_type: String,
    pub source_direction: SourceDirectionVO,
    pub frame_range: FrameRangeVO,
    pub bounds: Rect2D,
    pub visible: bool,
    pub motion_keyframes: Vec<MotionKeyframeVO>,
    pub brush_keyframes: Vec<BrushKeyframeVO>,
    pub drag_keyframes: Vec<DragKeyframeVO>,
}

impl AnimatorLayerManifestVO {
    #[must_use]
    pub fn new(
        layer_id: String,
        name: String,
        animation_type: String,
        source_direction: SourceDirectionVO,
        frame_range: FrameRangeVO,
        bounds: Rect2D,
    ) -> Self {
        Self {
            layer_id,
            name,
            animation_type,
            source_direction,
            frame_range,
            bounds,
            visible: true,
            motion_keyframes: Vec::new(),
            brush_keyframes: Vec::new(),
            drag_keyframes: Vec::new(),
        }
    }
}

/// Root manifest combining overall animation configurations and layers.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
#[serde(default)]
pub struct AnimatorManifestVO {
    pub total_frames: u64,
    pub fps: f64,
    pub duration_seconds: f64,
    pub layers: HashMap<String, AnimatorLayerManifestVO>,
    /// Camera keyframes generated from layer motion (follow-track + zoom).
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub camera_keyframes: Option<Vec<crate::taxonomy_animator_camera_vo::CameraKeyframe>>,
    /// Camera motion sequence for sampling.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub camera_motion: Option<crate::taxonomy_animator_camera_vo::CameraMotion>,
    /// Camera framing geometry used to compute the track.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub camera_framing_config: Option<crate::taxonomy_animator_canvas_vo::CameraFramingConfig>,
    /// Per-frame camera transform keyframes (position, rotation, zoom) for
    /// writing the standalone camera-manifest.json. Kept in memory for the
    /// writer; not part of the animator-manifest.json contract.
    #[serde(default, skip_serializing)]
    pub camera_transform_keyframes:
        Option<Vec<crate::taxonomy_animator_camera_vo::CameraTransformKeyframe>>,
}

impl AnimatorManifestVO {
    #[must_use]
    pub fn new(
        total_frames: u64,
        fps: f64,
        duration_seconds: f64,
        layers: HashMap<String, AnimatorLayerManifestVO>,
    ) -> Self {
        Self {
            total_frames,
            fps,
            duration_seconds,
            layers,
            camera_keyframes: None,
            camera_motion: None,
            camera_framing_config: None,
            camera_transform_keyframes: None,
        }
    }

    /// Populate the camera fields with the values computed by the animator
    /// runner. All fields are set to `None` by [`new`]; this builder makes
    /// them explicit at the call site.
    #[must_use]
    pub fn with_camera(
        self,
        camera_keyframes: Option<Vec<crate::taxonomy_animator_camera_vo::CameraKeyframe>>,
        camera_motion: Option<crate::taxonomy_animator_camera_vo::CameraMotion>,
        camera_framing_config: Option<crate::taxonomy_animator_canvas_vo::CameraFramingConfig>,
    ) -> Self {
        Self {
            camera_keyframes,
            camera_motion,
            camera_framing_config,
            ..self
        }
    }

    /// Set the per-frame camera transform keyframes written to the
    /// standalone camera manifest.
    #[must_use]
    pub fn with_camera_transform_keyframes(
        self,
        keyframes: Option<Vec<crate::taxonomy_animator_camera_vo::CameraTransformKeyframe>>,
    ) -> Self {
        Self {
            camera_transform_keyframes: keyframes,
            ..self
        }
    }

    pub fn to_json(&self) -> Result<String, serde_json::Error> {
        serde_json::to_string_pretty(self)
    }

    /// Parse an `AnimatorManifestVO` from a JSON string.
    pub fn from_json(json: &str) -> Result<Self, serde_json::Error> {
        serde_json::from_str(json)
    }
}
