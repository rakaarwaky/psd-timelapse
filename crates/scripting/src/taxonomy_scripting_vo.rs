//! Combined Scripting Taxonomy Value Objects.

use std::collections::HashMap;
use std::fmt;
use std::str::FromStr;
use std::sync::Arc;

use psd_shared::taxonomy_common_vo::{BlendMode, Bounds, Opacity, Rect2D};
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use serde::{Deserialize, Serialize};

use crate::taxonomy_scripting_constant::{DEFAULT_FPS, HOLD_AFTER_REVEAL_SECONDS};
use crate::taxonomy_scripting_entity::TimelineEntity;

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
        match s {
            "horizontal" => Ok(Self::Horizontal),
            "vertical" => Ok(Self::Vertical),
            "diagonal" => Ok(Self::Diagonal),
            other => Err(format!(
                "Unsupported motion axis: '{other}' (expected one of ['horizontal', 'vertical', 'diagonal'])"
            )),
        }
    }
}

/// Raw classification output for one layer before stateful direction alternation.
#[derive(Debug, Clone, PartialEq, Eq, Serialize, Deserialize)]
pub struct ClassificationResult {
    /// Category label (`"FX"`, `"BACKGROUND"`, or lowercased display name).
    pub category: String,
    /// Reveal style (`None`, `Brush`, or `Drag`).
    pub reveal_style: RevealStyleVO,
    /// Human-readable classification rationale.
    pub reason: String,
    /// Motion axis string (`""`, `"horizontal"`, `"vertical"`, or `"diagonal"`).
    pub motion: String,
    /// Semantic source direction cue if determined directly.
    pub source_direction: String,
}

/// Internal parsed layer record extracted from a PSD document.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct PsdLayerDataVO {
    /// Sanitized layer name.
    pub name: String,
    /// Stable layer identifier.
    pub layer_id: String,
    /// Visibility eye-toggle state.
    pub is_visible: bool,
    /// Raw layer bounding box left edge.
    pub left: i32,
    /// Raw layer bounding box top edge.
    pub top: i32,
    /// Raw layer bounding box width.
    pub width: i32,
    /// Raw layer bounding box height.
    pub height: i32,
    /// Opacity byte (`0..=255`).
    pub opacity: u8,
    /// Canonical shared `BlendMode` string key.
    pub blend_mode_key: String,
    /// Parent group ID when nested, `None` for top-level layers.
    pub parent_id: Option<String>,
    /// Whether this record is a layer group.
    pub is_group: bool,
    /// Tree depth (`0` for top-level).
    pub depth: usize,
    /// Tight non-transparent content left edge.
    pub content_left: i32,
    /// Tight non-transparent content top edge.
    pub content_top: i32,
    /// Tight non-transparent content width.
    pub content_width: i32,
    /// Tight non-transparent content height.
    pub content_height: i32,
    /// Principal-axis major extent of inked pixels.
    pub oriented_major: f64,
    /// Principal-axis minor extent of inked pixels.
    pub oriented_minor: f64,
    /// Principal-axis orientation angle in `[0.0, 180.0)` degrees.
    pub oriented_angle: f64,
    /// Optional sidecar mask filename for FX layers with real masks.
    pub mask_texture_path: Option<String>,
}

/// Stable identifier for one generated timeline.
#[derive(Debug, Clone, Default, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub struct TimelineIdVO {
    /// Timeline identifier value.
    pub value: String,
}

impl TimelineIdVO {
    /// Construct a `TimelineIdVO`.
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        Self {
            value: value.into(),
        }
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

/// Final classification result for a single layer (with resolved direction).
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
    pub source_direction: String,
}

impl Default for LayerClassificationVO {
    fn default() -> Self {
        Self {
            category: String::new(),
            reveal_style: RevealStyleVO::None,
            reason: String::new(),
            motion: String::new(),
            source_direction: "top".to_owned(),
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
    pub source_direction: String,
    /// Post-reveal silhouette clip phase in seconds.
    pub clip_duration: f64,
}

/// Resolved timing and naming context for building one scripting manifest.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ManifestContextVO {
    /// Target FPS.
    pub fps: f64,
    /// Total timeline frame count.
    pub total_frames: u64,
    /// Total timeline duration in seconds.
    pub total_duration: f64,
    /// Optional source PSD path string.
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
}

impl Default for ManifestContextVO {
    fn default() -> Self {
        Self {
            fps: DEFAULT_FPS,
            total_frames: 0,
            total_duration: 0.0,
            psd_path: None,
            names: None,
            visibility: None,
            layer_bounds: HashMap::new(),
            blend_modes: None,
            mask_paths: None,
        }
    }
}

/// Immutable ordered collection of timeline actions.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
pub struct TimelineActionsVO {
    /// Ordered timeline actions.
    pub values: Vec<TimelineAction>,
}

impl TimelineActionsVO {
    /// Construct from an iterator of `TimelineAction`.
    #[must_use]
    pub fn from_iter_actions(actions: impl IntoIterator<Item = TimelineAction>) -> Self {
        Self {
            values: actions.into_iter().collect(),
        }
    }

    /// Return `true` when there are no actions.
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.values.is_empty()
    }

    /// Return the number of actions.
    #[must_use]
    pub fn len(&self) -> usize {
        self.values.len()
    }

    /// Borrow the underlying action slice.
    #[must_use]
    pub fn as_slice(&self) -> &[TimelineAction] {
        &self.values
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

// ── AES402 single-entry-point envelopes ──────────────────────────────────────

/// Request verbs the Scripting aggregate dispatches on.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Default, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum ScriptingOperationVO {
    /// Parse ordered top-level layers from a PSD.
    ParsePsd,
    /// Validate a PSD and return metadata.
    ValidatePsd,
    /// Classify ordered layers.
    ClassifyLayers,
    /// Generate a sequential timeline.
    GenerateTimeline,
    /// Serialize a timeline manifest to disk.
    GenerateManifest,
    /// Run the complete validate -> parse -> classify -> timeline -> manifest flow.
    #[default]
    Orchestrate,
}

/// One requested Scripting verb and its operands.
#[derive(Debug, Clone, Default)]
pub struct ScriptingRequestVO {
    /// Requested operation verb.
    pub operation: ScriptingOperationVO,
    /// Optional PSD file path.
    pub psd_path: Option<PsdFilePathVO>,
    /// Optional layer list.
    pub layers: Option<Vec<LayerVO>>,
    /// Optional timeline configuration.
    pub config: Option<TimelineConfigVO>,
    /// Optional timeline entity.
    pub timeline: Option<TimelineEntity>,
    /// Optional layer bounds map for manifest generation.
    pub layer_bounds: Option<HashMap<String, Rect2D>>,
    /// Optional output manifest path.
    pub output_path: Option<ManifestPathVO>,
    /// Optional stage progress callback.
    pub stage_progress: Option<StageProgressCallback>,
}

impl ScriptingRequestVO {
    /// Create a request envelope tagged with `operation` and empty operands.
    #[must_use]
    pub fn new(operation: ScriptingOperationVO) -> Self {
        Self {
            operation,
            ..Self::default()
        }
    }
}

/// Envelope wrapping the concrete value each Scripting verb returns.
#[derive(Debug, Clone, PartialEq)]
pub struct ScriptingResponseVO {
    /// Executed operation verb.
    pub operation: ScriptingOperationVO,
    /// Parsed layers (for `ParsePsd`).
    pub layers: Option<Vec<LayerVO>>,
    /// Validated PSD metadata (for `ValidatePsd`).
    pub psd_info: Option<PsdInfoVO>,
    /// Layer classifications (for `ClassifyLayers`).
    pub classifications: Option<Vec<LayerClassificationVO>>,
    /// Generated timeline (for `GenerateTimeline`).
    pub timeline: Option<TimelineEntity>,
    /// Written manifest path (for `GenerateManifest` / `Orchestrate`).
    pub manifest_path: Option<ManifestPathVO>,
}

impl ScriptingResponseVO {
    /// Create an empty response envelope tagged with `operation`.
    #[must_use]
    pub const fn new(operation: ScriptingOperationVO) -> Self {
        Self {
            operation,
            layers: None,
            psd_info: None,
            classifications: None,
            timeline: None,
            manifest_path: None,
        }
    }
}
