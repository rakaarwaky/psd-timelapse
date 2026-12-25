//! Combined Scripting Taxonomy Value Objects.

use std::fmt;
use std::fs;
use std::path::Path;
use std::sync::Arc;

use psd_shared::taxonomy_common_vo::{BlendMode, Bounds, Opacity, Rect2D};
use serde::{Deserialize, Serialize};

use crate::taxonomy_scripting_constant::{DEFAULT_FPS, HOLD_AFTER_REVEAL_SECONDS};
use crate::taxonomy_scripting_error::ScriptingError;

/// Z-order layer position in the compositor stack.
#[derive(
    Debug, Clone, Copy, PartialEq, Eq, PartialOrd, Ord, Hash, Default, Serialize, Deserialize,
)]
#[repr(i8)]
pub enum ZLayer {
    /// Lowest layer (background).
    Bottom = -1,
    /// Middle artwork layer.
    #[default]
    Middle = 0,
    /// Upper layer.
    Top = 1,
    /// Topmost layer in the document.
    Topmost = 2,
}

impl ZLayer {
    /// Return the signed integer rank matching Python `ZLayer.value`.
    #[must_use]
    pub const fn rank(self) -> i8 {
        self as i8
    }
}

/// Unique identifier for a PSD layer.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct LayerId {
    /// Canonical string layer ID (e.g. `"layer_1"`).
    pub value: String,
}

impl LayerId {
    /// Construct a `LayerId`.
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self {
            value: value.into(),
        }
    }
}

impl fmt::Display for LayerId {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.value)
    }
}

impl From<&str> for LayerId {
    fn from(value: &str) -> Self {
        Self::new(value)
    }
}

impl From<String> for LayerId {
    fn from(value: String) -> Self {
        Self::new(value)
    }
}

/// Reveal animation style (FR-SCRIPTING-002).
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum RevealStyleVO {
    /// Static layer (background or FX) with no reveal motion.
    #[default]
    None,
    /// Directional brush reveal.
    Brush,
    /// Drag-in reveal.
    Drag,
}

impl RevealStyleVO {
    /// Return the canonical lowercase string label matching Python `RevealStyleVO.value`.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::None => "none",
            Self::Brush => "brush",
            Self::Drag => "drag",
        }
    }
}

impl fmt::Display for RevealStyleVO {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

/// Axis of travel for a moving layer.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
pub enum MotionAxis {
    /// Horizontal travel axis.
    Horizontal,
    /// Vertical travel axis.
    Vertical,
    /// Diagonal travel axis.
    Diagonal,
}

impl MotionAxis {
    /// Return the canonical lowercase string label.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Horizontal => "horizontal",
            Self::Vertical => "vertical",
            Self::Diagonal => "diagonal",
        }
    }
}

impl fmt::Display for MotionAxis {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

/// Resolved semantic source direction for a layer.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[serde(rename_all = "kebab-case")]
pub enum SourceDirection {
    /// Vertical axis, top side.
    #[default]
    Top,
    /// Vertical axis, bottom side.
    Bottom,
    /// Horizontal axis, left side.
    Left,
    /// Horizontal axis, right side.
    Right,
    /// Center of the canvas.
    Center,
    /// Diagonal toward bottom-left.
    BottomLeft,
    /// Diagonal toward bottom-right.
    BottomRight,
}

impl SourceDirection {
    /// Return the canonical lowercase string label.
    #[must_use]
    pub const fn as_str(self) -> &'static str {
        match self {
            Self::Top => "top",
            Self::Bottom => "bottom",
            Self::Left => "left",
            Self::Right => "right",
            Self::Center => "center",
            Self::BottomLeft => "bottom-left",
            Self::BottomRight => "bottom-right",
        }
    }
}

impl fmt::Display for SourceDirection {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.as_str())
    }
}

/// Configuration for timeline generation.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct TimelineConfigVO {
    /// Target frames per second.
    pub fps: f64,
    /// Shot-transition hold inserted after an animated layer's reveal + clip
    /// when another animated layer follows (FR-SCRIPTING-003).
    pub hold_after_reveal: f64,
}

impl Default for TimelineConfigVO {
    fn default() -> Self {
        Self {
            fps: DEFAULT_FPS,
            hold_after_reveal: HOLD_AFTER_REVEAL_SECONDS,
        }
    }
}

/// Structured metadata about a PSD file.
#[derive(Debug, Clone, Copy, Default, PartialEq, Eq, Serialize, Deserialize)]
pub struct PsdInfoVO {
    /// Whether the PSD contains at least one layer.
    pub has_layers: bool,
    /// Canvas width in pixels.
    pub width: i64,
    /// Canvas height in pixels.
    pub height: i64,
    /// Total layer count (including group descendants, excluding section dividers).
    pub layer_count: usize,
    /// Top-level layer count.
    pub top_level_count: usize,
}

/// Layer classification result for a single layer (with resolved direction).
#[derive(Debug, Clone, PartialEq, Eq, Default, Serialize, Deserialize)]
pub struct LayerClassificationVO {
    /// Category label.
    pub category: String,
    /// Reveal style.
    pub reveal_style: RevealStyleVO,
    /// Human-readable classification rationale.
    pub reason: String,
    /// Motion axis (`None` when the layer is static).
    pub motion: Option<MotionAxis>,
    /// Resolved semantic source direction.
    pub source_direction: SourceDirection,
}

/// Generic layer representation used within the scripting domain.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct LayerVO {
    /// Unique layer identifier.
    pub layer_id: LayerId,
    /// Layer name.
    pub name: String,
    /// Content bounds and orientation angle.
    pub bounds: Bounds,
    /// Normalized opacity in `[0.0, 1.0]`.
    pub opacity: Opacity,
    /// Visual z-order rank.
    pub z_layer: ZLayer,
    /// Blend mode.
    pub blend_mode: BlendMode,
    /// PSD visibility eye-toggle state.
    pub is_visible: bool,
    /// Optional sidecar mask filename.
    pub mask_texture_path: Option<String>,
}

impl LayerVO {
    /// Construct a `LayerVO` with default bounds, full opacity, middle z-order, normal blend, visible.
    #[must_use]
    pub fn new(layer_id: impl Into<LayerId>, name: impl Into<String>) -> Self {
        Self {
            layer_id: layer_id.into(),
            name: name.into(),
            bounds: Bounds::default(),
            opacity: Opacity::default(),
            z_layer: ZLayer::Middle,
            blend_mode: BlendMode::Normal,
            is_visible: true,
            mask_texture_path: None,
        }
    }

    /// Return the canonical layer name, whitespace-trimmed only.
    #[must_use]
    pub fn display_name(&self) -> &str {
        self.name.trim()
    }
}

/// Action representing a single layer animation in the timeline.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct TimelineAction {
    /// Canonical layer identifier.
    pub layer_id: String,
    /// Action start time in seconds.
    pub start_time: f64,
    /// Reveal duration in seconds.
    pub duration: f64,
    /// Reveal style.
    pub reveal_style: RevealStyleVO,
    /// Motion axis (`None` when the layer is static).
    pub motion: Option<MotionAxis>,
    /// Resolved semantic source direction.
    pub source_direction: SourceDirection,
    /// Post-reveal silhouette clip phase in seconds.
    pub clip_duration: f64,
}

/// Stage progress callback wrapper for `ScriptingRequestVO`.
#[derive(Clone)]
pub struct StageProgressCallback {
    inner: Arc<dyn Fn(&str) + Send + Sync>,
}

impl StageProgressCallback {
    /// Wrap a thread-safe stage progress closure.
    #[must_use]
    pub fn new(callback: impl Fn(&str) + Send + Sync + 'static) -> Self {
        Self {
            inner: Arc::new(callback),
        }
    }

    /// Emit one pipeline stage label.
    pub fn emit(&self, stage: &str) {
        (self.inner)(stage);
    }
}

impl fmt::Debug for StageProgressCallback {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str("StageProgressCallback(..)")
    }
}

const fn default_layer_visible() -> bool {
    true
}

fn default_layer_blend_mode() -> String {
    "normal".to_owned()
}

fn deserialize_blend_mode<'de, D>(deserializer: D) -> Result<String, D::Error>
where
    D: serde::Deserializer<'de>,
{
    let value: Option<String> = Option::deserialize(deserializer)?;
    Ok(value
        .filter(|s| !s.is_empty())
        .unwrap_or_else(default_layer_blend_mode))
}

/// Individual layer manifest entry within a [`ScriptingManifest`].
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct LayerManifest {
    /// Canonical layer identifier (e.g. `"layer_1"`).
    pub id: String,
    /// Canonical display name.
    pub name: String,
    /// Tight content bounds in document coordinates.
    pub bounds: Rect2D,
    /// PSD visibility eye-toggle state.
    #[serde(default = "default_layer_visible")]
    pub visible: bool,
    /// Filesystem-safe relative sequence folder (e.g. `"layer_1/"`).
    pub sequence_folder: String,
    /// Reveal style string (`"none"`, `"brush"`, `"drag"`).
    pub animation_type: String,
    /// Motion axis (`""`, `"horizontal"`, `"vertical"`, `"diagonal"`).
    pub motion: String,
    /// Semantic source direction (`"top"`, `"bottom"`, `"left"`, `"right"`, `"center"`, `"top-left"`, `"top-right"`, `"bottom-left"`, `"bottom-right"`).
    pub source_direction: String,
    /// Inclusive-start / exclusive-end frame range `[start_frame, end_frame]`.
    pub visible_range: (u64, u64),
    /// Layer visibility or reveal duration in seconds (rounded to 3 decimal places).
    pub duration: f64,
    /// Post-reveal silhouette clip duration in seconds (rounded to 3 decimal places).
    pub clip_duration: f64,
    /// Canonical snake_case blend mode string.
    #[serde(
        default = "default_layer_blend_mode",
        deserialize_with = "deserialize_blend_mode"
    )]
    pub blend_mode: String,
    /// Optional sidecar mask filename for FX layers with real masks.
    pub mask_texture_path: Option<String>,
}

/// PSD document canvas dimensions in pixels.
///
/// Written into the manifest's `canvas` field by the manifest writer when the
/// orchestrator resolves the PSD header, so the compositor's fit-transform
/// fallback (the manifest-canvas `compute_psd_fit_transform(psd_w, psd_h, 1080,
/// 1920)`) scales identically to the imported-comp fit the importer actually
/// used to place the footage layers.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct CanvasVO {
    /// Canvas width in pixels.
    pub width: f64,
    /// Canvas height in pixels.
    pub height: f64,
}

/// Sequential layer timeline manifest produced by the Scripting crate.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ScriptingManifest {
    /// Optional PSD document canvas size; used by the compositor's
    /// fit-transform fallback when the imported-comp size is unavailable.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub canvas: Option<CanvasVO>,
    /// Source PSD path string, if known.
    pub psd_path: Option<String>,
    /// Total frame count for the timeline.
    pub total_frames: u64,
    /// Target frames per second.
    pub fps: f64,
    /// Total timeline duration in seconds (rounded to 3 decimal places by the writer to avoid IEEE-754 noise).
    pub duration_seconds: f64,
    /// Ordered layer manifest entries.
    pub layers: Vec<LayerManifest>,
}

impl Default for ScriptingManifest {
    fn default() -> Self {
        Self {
            canvas: None,
            psd_path: None,
            total_frames: 0,
            fps: DEFAULT_FPS,
            duration_seconds: 0.0,
            layers: Vec::new(),
        }
    }
}

impl ScriptingManifest {
    /// Serialize the manifest as pretty-printed JSON (2-space indent, matching Python `json.dumps(..., indent=2)`).
    pub fn to_json(&self) -> Result<String, serde_json::Error> {
        serde_json::to_string_pretty(self)
    }

    /// Deserialize a `ScriptingManifest` from a JSON string.
    pub fn from_json(raw: &str) -> Result<Self, ScriptingError> {
        serde_json::from_str(raw).map_err(|error| {
            ScriptingError::scripting_manifest(format!(
                "failed to parse scripting manifest JSON: {error}"
            ))
        })
    }

    /// Read and deserialize a `ScriptingManifest` from a JSON file on disk.
    pub fn from_file(path: impl AsRef<Path>) -> Result<Self, ScriptingError> {
        let path = path.as_ref();
        let raw = fs::read_to_string(path).map_err(|error| {
            ScriptingError::scripting_manifest(format!(
                "failed to read scripting manifest '{}': {error}",
                path.display()
            ))
        })?;
        serde_json::from_str(&raw).map_err(|error| {
            ScriptingError::scripting_manifest(format!(
                "failed to parse scripting manifest '{}': {error}",
                path.display()
            ))
        })
    }
}
