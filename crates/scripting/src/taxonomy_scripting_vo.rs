//! Combined Scripting Taxonomy Value Objects.

use std::collections::HashMap;
use std::fmt;
use std::fs;
use std::path::Path;
use std::str::FromStr;
use std::sync::Arc;

use psd_shared::taxonomy_common_vo::{AnimationTypeVO, BlendMode, Bounds, Opacity, Rect2D};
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

impl FromStr for RevealStyleVO {
    type Err = String;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        match s.trim().to_ascii_lowercase().as_str() {
            "none" => Ok(Self::None),
            "brush" => Ok(Self::Brush),
            "drag" => Ok(Self::Drag),
            other => Err(format!("unsupported reveal style: {other}")),
        }
    }
}

impl From<RevealStyleVO> for AnimationTypeVO {
    fn from(style: RevealStyleVO) -> Self {
        match style {
            RevealStyleVO::None => Self::None,
            RevealStyleVO::Brush => Self::Brush,
            RevealStyleVO::Drag => Self::Drag,
        }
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

impl FromStr for MotionAxis {
    type Err = String;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        match s.trim().to_ascii_lowercase().as_str() {
            "horizontal" => Ok(Self::Horizontal),
            "vertical" => Ok(Self::Vertical),
            "diagonal" => Ok(Self::Diagonal),
            other => Err(format!(
                "Unsupported motion axis: '{other}' (expected one of ['horizontal', 'vertical', 'diagonal'])"
            )),
        }
    }
}

/// Resolved semantic source direction for a layer.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[serde(rename_all = "lowercase")]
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

impl FromStr for SourceDirection {
    type Err = String;

    fn from_str(s: &str) -> Result<Self, Self::Err> {
        match s.trim().to_ascii_lowercase().as_str() {
            "top" => Ok(Self::Top),
            "bottom" => Ok(Self::Bottom),
            "left" => Ok(Self::Left),
            "right" => Ok(Self::Right),
            "center" => Ok(Self::Center),
            "bottom-left" => Ok(Self::BottomLeft),
            "bottom-right" => Ok(Self::BottomRight),
            other => Err(format!(
                "Unsupported source direction: '{other}' (expected one of ['top', 'bottom', 'left', 'right', 'center', 'bottom-left', 'bottom-right'])"
            )),
        }
    }
}

/// Configuration for timeline generation.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct TimelineConfigVO {
    /// Target frames per second.
    pub fps: f64,
    /// Shot-transition hold inserted after an animated layer's reveal + clip
    /// when another animated layer follows (FR-SCRIPTING-003). An explicit
    /// override is already final seconds and is NOT divided by
    /// `TIMELINE_SPEED_FACTOR`; the default comes from the scaled
    /// `HOLD_AFTER_REVEAL_SECONDS`.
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
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct LayerClassificationVO {
    /// Category label.
    pub category: String,
    /// Reveal style.
    pub reveal_style: RevealStyleVO,
    /// Human-readable classification rationale.
    pub reason: String,
    /// Motion axis (`""`, `"horizontal"`, `"vertical"`, or `"diagonal"`).
    pub motion: String,
    /// Resolved semantic source direction.
    pub source_direction: SourceDirection,
}

impl Default for LayerClassificationVO {
    fn default() -> Self {
        Self {
            category: String::new(),
            reveal_style: RevealStyleVO::None,
            reason: String::new(),
            motion: String::new(),
            source_direction: SourceDirection::Top,
        }
    }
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
    /// Motion axis (`""`, `"horizontal"`, `"vertical"`, or `"diagonal"`).
    pub motion: String,
    /// Resolved semantic source direction.
    pub source_direction: SourceDirection,
    /// Post-reveal silhouette clip phase in seconds.
    pub clip_duration: f64,
}

/// Resolved timing and naming context for building one scripting manifest.
///
/// Note: `fps`, `total_frames`, and `total_duration` were previously written into
/// this struct by the manifest writer from the timeline/target FrameRate; they are
/// now removed — callers only need to populate `layer_bounds` and the optional layer
/// metadata maps (or build one via [`ManifestContextVO::from_layers`]).
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
pub struct ManifestContextVO {
    /// Optional source PSD path string (used as fallback if `psd_path` arg is `None`).
    pub psd_path: Option<String>,
    /// Optional layer-id -> display-name map.
    pub names: Option<HashMap<String, String>>,
    /// Optional layer-id -> visibility map.
    pub visibility: Option<HashMap<String, bool>>,
    /// Layer-id -> content bounds map.
    pub layer_bounds: HashMap<String, Rect2D>,
    /// Optional layer-id -> blend mode string map.
    pub blend_modes: Option<HashMap<String, String>>,
    /// Optional layer-id -> sidecar mask filename map.
    pub mask_paths: Option<HashMap<String, String>>,
    /// PSD document canvas size (width, height) in pixels, if known.
    /// Written into the manifest's `canvas` field so downstream consumers
    /// (the compositor's fit-transform fallback) can compute the same
    /// PSD-to-comp scaling the importer actually used.
    pub psd_canvas: Option<(f64, f64)>,
}

impl ManifestContextVO {
    /// Build a `ManifestContextVO` populated with names, bounds, visibility,
    /// blend modes, and mask paths from parsed `layers`.
    #[must_use]
    pub fn from_layers(layers: &[LayerVO]) -> Self {
        let mut names = HashMap::with_capacity(layers.len());
        let mut layer_bounds = HashMap::with_capacity(layers.len());
        let mut visibility = HashMap::with_capacity(layers.len());
        let mut blend_modes = HashMap::with_capacity(layers.len());
        let mut mask_paths = HashMap::new();

        for layer in layers {
            let id = layer.layer_id.value.clone();
            names.insert(id.clone(), layer.display_name().to_owned());
            layer_bounds.insert(id.clone(), layer.bounds.into());
            visibility.insert(id.clone(), layer.is_visible);
            blend_modes.insert(id.clone(), layer.blend_mode.as_str().to_owned());
            if let Some(mask_path) = &layer.mask_texture_path {
                mask_paths.insert(id, mask_path.clone());
            }
        }

        Self {
            psd_path: None,
            names: Some(names),
            visibility: Some(visibility),
            layer_bounds,
            blend_modes: Some(blend_modes),
            mask_paths: Some(mask_paths),
            psd_canvas: None,
        }
    }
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

/// Individual layer manifest entry within a [`ScriptingManifest`].
///
/// `visible`, `blend_mode`, and `mask_texture_path` carry `#[serde(default)]`
/// so that a manifest written by an older scripting version (or a hand-edited
/// file) still deserialises with the documented defaults: `visible = true`,
/// `blend_mode = "normal"`, `mask_texture_path = None`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct LayerManifest {
    /// Canonical layer identifier (e.g. `"layer_1"`).
    pub id: String,
    /// Canonical display name.
    pub name: String,
    /// Tight content bounds in document coordinates.
    pub bounds: Rect2D,
    /// PSD visibility eye-toggle state.
    #[serde(default = "default_visible", deserialize_with = "deserialize_visible")]
    pub visible: bool,
    /// Filesystem-safe relative sequence folder (e.g. `"layer_1/"`).
    pub sequence_folder: String,
    /// Reveal animation type (`"none"`, `"brush"`, `"drag"`).
    pub animation_type: AnimationTypeVO,
    /// Motion axis (`""`, `"horizontal"`, `"vertical"`, `"diagonal"`).
    pub motion: String,
    /// Semantic source direction (`"center"`, `"top"`, `"bottom"`, `"left"`, `"right"`, etc.).
    pub source_direction: String,
    /// Inclusive-start / exclusive-end frame range `[start_frame, end_frame]`.
    pub visible_range: (u64, u64),
    /// Layer visibility or reveal duration in seconds (rounded to 3 decimal places).
    pub duration: f64,
    /// Post-reveal silhouette clip duration in seconds (rounded to 3 decimal places).
    pub clip_duration: f64,
    /// Canonical snake_case blend mode string.
    #[serde(
        default = "default_blend_mode",
        deserialize_with = "deserialize_blend_mode"
    )]
    pub blend_mode: String,
    /// Optional sidecar mask filename for FX layers with real masks.
    #[serde(default)]
    pub mask_texture_path: Option<String>,
}

/// `true` — PSD layers are visible unless the manifest says otherwise.
const fn default_visible() -> bool {
    true
}

/// `"normal"` — the default EffectCraft blend mode.
fn default_blend_mode() -> String {
    "normal".to_owned()
}

// Older manifests treated a malformed visibility as visible.
fn deserialize_visible<'de, D: serde::Deserializer<'de>>(
    deserializer: D,
) -> Result<bool, D::Error> {
    let value = serde_json::Value::deserialize(deserializer)?;
    Ok(value.as_bool().unwrap_or(true))
}

// Missing, null and empty blend modes all resolve to the default mode.
fn deserialize_blend_mode<'de, D: serde::Deserializer<'de>>(
    deserializer: D,
) -> Result<String, D::Error> {
    Ok(Option::<String>::deserialize(deserializer)?
        .filter(|value| !value.is_empty())
        .unwrap_or_else(default_blend_mode))
}

impl LayerManifest {
    /// Return the blend mode, falling back to `"normal"` when the stored value
    /// is empty (i.e. the field was absent from the manifest).
    #[must_use]
    pub fn blend_mode_or_default(&self) -> &str {
        if self.blend_mode.is_empty() {
            "normal"
        } else {
            &self.blend_mode
        }
    }
}

/// PSD document canvas dimensions in pixels.
///
/// Written into the manifest's `canvas` field by the manifest writer when the
/// orchestrator resolves the PSD header, so the compositor's fit-transform
/// fallback (the manifest-canvas `fit_canvas((psd_w, psd_h), (1080, 1920))`)
/// scales identically to the imported-comp fit the importer actually used to
/// place the footage layers.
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
