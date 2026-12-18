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
///
/// Note: `fps`, `total_frames`, and `total_duration` are populated by the
/// manifest writer from the timeline and target `FrameRate`; callers only need
/// to populate `layer_bounds` and the optional layer metadata maps (or build
/// one via [`ManifestContextVO::from_layers`]).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct ManifestContextVO {
    /// Target FPS (writer-populated from the timeline/config when generating a manifest).
    pub fps: f64,
    /// Total timeline frame count (writer-populated).
    pub total_frames: u64,
    /// Total timeline duration in seconds (writer-populated).
    pub total_duration: f64,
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
            layer_bounds.insert(
                id.clone(),
                Rect2D {
                    x: layer.bounds.x,
                    y: layer.bounds.y,
                    width: layer.bounds.width,
                    height: layer.bounds.height,
                },
            );
            visibility.insert(id.clone(), layer.is_visible);
            blend_modes.insert(id.clone(), layer.blend_mode.as_str().to_owned());
            if let Some(mask_path) = &layer.mask_texture_path {
                mask_paths.insert(id, mask_path.clone());
            }
        }

        Self {
            names: Some(names),
            visibility: Some(visibility),
            layer_bounds,
            blend_modes: Some(blend_modes),
            mask_paths: Some(mask_paths),
            ..Self::default()
        }
    }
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

