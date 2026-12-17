//! Animator manifest value objects representing outputs.
//! Also defines the single-entry-point request/response envelopes for the
//! Animator aggregate's `execute` method (AES402).

use std::collections::HashMap;
use std::fmt;

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::{FilePath, Rect2D};
use serde::{Deserialize, Serialize};

/// Progress callback reporting `(done, total, layer_id)` to the caller.
pub type ProgressCallback = for<'a> fn(i64, i64, &'a str);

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

    /// Construct after validating against `VALID_DIRECTIONS`.
    ///
    /// Raises `ValueError`-equivalent (the Python source raises
    /// `ValueError` in `__post_init__`) via `Err` for unknown edges so
    /// downstream geometry can fall back to a sanitized linear path instead
    /// of silently treating every invalid direction as `center` (review S1).
    pub fn try_new(value: impl Into<String>) -> Result<Self, String> {
        let instance = Self::new(value);
        instance.validate()?;
        Ok(instance)
    }

    /// Expose the known entrance edges for parameterized tests (review S5).
    #[must_use]
    pub fn valid_directions() -> &'static [&'static str] {
        VALID_DIRECTIONS
    }
}

impl fmt::Display for SourceDirectionVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.value)
    }
}

impl From<&str> for SourceDirectionVO {
    fn from(value: &str) -> Self {
        Self::new(value)
    }
}

impl From<String> for SourceDirectionVO {
    fn from(value: String) -> Self {
        Self::new(value)
    }
}

const VALID_DIRECTIONS: &[&str] = &[
    "top",
    "bottom",
    "left",
    "right",
    "center",
    "top-left",
    "top-right",
    "bottom-left",
    "bottom-right",
];

impl SourceDirectionVO {
    pub fn validate(&self) -> Result<(), String> {
        if VALID_DIRECTIONS.contains(&self.value.as_str()) {
            Ok(())
        } else {
            Err(format!("Invalid source direction: {}", self.value))
        }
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
    /// Shared 9:16 canvas mapping for the compositor to apply to EffectCraft.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub canvas_mapping: Option<crate::taxonomy_animator_canvas_vo::CanvasMapping>,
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
            canvas_mapping: None,
            camera_keyframes: None,
            camera_motion: None,
            camera_framing_config: None,
            camera_transform_keyframes: None,
        }
    }

    /// Populate the canvas-mapping and camera fields with the values computed
    /// by the animator runner. All four fields are set to `None` by [`new`];
    /// this builder makes them explicit at the call site.
    #[must_use]
    pub fn with_canvas_and_camera(
        self,
        canvas_mapping: Option<crate::taxonomy_animator_canvas_vo::CanvasMapping>,
        camera_keyframes: Option<Vec<crate::taxonomy_animator_camera_vo::CameraKeyframe>>,
        camera_motion: Option<crate::taxonomy_animator_camera_vo::CameraMotion>,
        camera_framing_config: Option<crate::taxonomy_animator_canvas_vo::CameraFramingConfig>,
    ) -> Self {
        Self {
            canvas_mapping,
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

/// Request verbs the Animator aggregate dispatches on.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum AnimatorOperationVO {
    Orchestrate,
    ReadManifest,
    CalculateTimeline,
    WriteManifest,
}

impl fmt::Display for AnimatorOperationVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        match self {
            Self::Orchestrate => f.write_str("orchestrate"),
            Self::ReadManifest => f.write_str("read_manifest"),
            Self::CalculateTimeline => f.write_str("calculate_timeline"),
            Self::WriteManifest => f.write_str("write_manifest"),
        }
    }
}

/// One requested Animator verb and its operands.
#[derive(Debug, Clone)]
pub struct AnimatorRequestVO {
    pub operation: AnimatorOperationVO,
    pub manifest_path: Option<FilePath>,
    pub animator_manifest: Option<AnimatorManifestVO>,
    pub output_path: Option<FilePath>,
    pub psd_path: Option<FilePath>,
    pub scripting_manifest: Option<ScriptingManifest>,
    pub progress_callback: Option<ProgressCallback>,
}

impl AnimatorRequestVO {
    #[must_use]
    pub fn new(operation: AnimatorOperationVO) -> Self {
        Self {
            operation,
            manifest_path: None,
            animator_manifest: None,
            output_path: None,
            psd_path: None,
            scripting_manifest: None,
            progress_callback: None,
        }
    }

    #[must_use]
    pub fn orchestrate(manifest_path: FilePath) -> Self {
        Self {
            operation: AnimatorOperationVO::Orchestrate,
            manifest_path: Some(manifest_path),
            animator_manifest: None,
            output_path: None,
            psd_path: None,
            scripting_manifest: None,
            progress_callback: None,
        }
    }

    #[must_use]
    pub fn with_progress_callback(mut self, progress_callback: ProgressCallback) -> Self {
        self.progress_callback = Some(progress_callback);
        self
    }

    #[must_use]
    pub fn with_output_path(mut self, output_path: FilePath) -> Self {
        self.output_path = Some(output_path);
        self
    }

    #[must_use]
    pub fn with_psd_path(mut self, psd_path: FilePath) -> Self {
        self.psd_path = Some(psd_path);
        self
    }

    #[must_use]
    pub fn with_manifest_path(mut self, manifest_path: FilePath) -> Self {
        self.manifest_path = Some(manifest_path);
        self
    }

    #[must_use]
    pub fn with_scripting_manifest(mut self, scripting_manifest: ScriptingManifest) -> Self {
        self.scripting_manifest = Some(scripting_manifest);
        self
    }

    #[must_use]
    pub fn with_animator_manifest(mut self, animator_manifest: AnimatorManifestVO) -> Self {
        self.animator_manifest = Some(animator_manifest);
        self
    }
}

/// Envelope wrapping the concrete value each Animator verb returns.
#[derive(Debug, Clone, PartialEq)]
pub struct AnimatorResponseVO {
    pub operation: AnimatorOperationVO,
    /// Scripting manifest read from disk (for `ReadManifest`).
    pub scripting_manifest: Option<ScriptingManifest>,
    /// Animator manifest computed from a scripting manifest (for `CalculateTimeline`).
    pub animator_manifest: Option<AnimatorManifestVO>,
    /// Written manifest path (for `WriteManifest` / `Orchestrate`).
    pub manifest_path: Option<FilePath>,
}

impl AnimatorResponseVO {
    #[must_use]
    pub const fn new(operation: AnimatorOperationVO) -> Self {
        Self {
            operation,
            scripting_manifest: None,
            animator_manifest: None,
            manifest_path: None,
        }
    }

    #[must_use]
    pub fn with_scripting_manifest(mut self, value: ScriptingManifest) -> Self {
        self.scripting_manifest = Some(value);
        self
    }

    #[must_use]
    pub fn with_animator_manifest(mut self, value: AnimatorManifestVO) -> Self {
        self.animator_manifest = Some(value);
        self
    }

    #[must_use]
    pub fn with_manifest_path(mut self, path: FilePath) -> Self {
        self.manifest_path = Some(path);
        self
    }
}
