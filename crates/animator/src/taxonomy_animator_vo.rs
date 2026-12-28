//! Animator manifest value objects representing outputs.
//! Also defines the single-entry-point request/response envelopes for the
//! Animator aggregate's `execute` method (AES402).

use std::collections::HashMap;
use std::fmt;

use psd_shared::taxonomy_common_vo::{AnimationTypeVO, Rect2D};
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
    pub animation_type: AnimationTypeVO,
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
        animation_type: AnimationTypeVO,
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
    /// Camera framing geometry used to compute the track.
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub camera_framing_config: Option<crate::taxonomy_animator_canvas_vo::CameraFramingConfig>,
    /// Per-frame camera transform keyframes (position, rotation, zoom) for
    /// writing the standalone camera-manifest.json. Kept in memory for the
    /// writer; not part of the animator-manifest.json contract.
    #[serde(default, skip_serializing)]
    pub camera_transform_keyframes:
        Option<Vec<crate::taxonomy_animator_camera_vo::CameraTransformKeyframe>>,
    /// Full `CameraTimeline` (5 phases + animated ranges) written to the
    /// standalone camera-manifest.json alongside the flat keyframe list,
    /// making the document human/AI-readable.
    #[serde(default, skip_serializing)]
    pub camera_timeline: Option<crate::taxonomy_animator_camera_vo::CameraTimeline>,
    /// Authoritative 3D-layer whitelist (layer names that MUST have `threeD` +
    /// `motionBlur` enabled in EffectCraft). Owned by the camera projection
    /// capability; carried to the writer so `camera-manifest.json` can emit
    /// `three_d_layers` without recomputing the set.
    #[serde(default, skip_serializing)]
    pub camera_three_d_layers: Vec<String>,
    /// Pre-built brush-manifest payload owned by the brush path capability
    /// (`IAnimateBrushProtocol::build_brush_manifest`). Carried to the writer
    /// so `brush-manifest.json` can be serialised without re-collecting the
    /// per-layer entries from `layers`.
    #[serde(default, skip_serializing)]
    pub brush_manifest_build: Option<crate::taxonomy_animator_vo::BrushManifestBuildVO>,
    /// Pre-built drag-manifest payload owned by the drag path capability
    /// (`IDragPathGeneratorProtocol::build_drag_manifest`). Carried to the
    /// writer so `drag-manifest.json` can be serialised without re-collecting
    /// the per-layer entries from `layers`.
    #[serde(default, skip_serializing)]
    pub drag_manifest_build: Option<crate::taxonomy_animator_vo::DragManifestBuildVO>,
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
            camera_framing_config: None,
            camera_transform_keyframes: None,
            camera_timeline: None,
            camera_three_d_layers: Vec::new(),
            brush_manifest_build: None,
            drag_manifest_build: None,
        }
    }

    /// Populate the camera fields with the values computed by the animator
    /// runner. All fields are set to `None` by [`new`]; this builder makes
    /// them explicit at the call site.
    #[must_use]
    pub fn with_camera(
        self,
        camera_framing_config: Option<crate::taxonomy_animator_canvas_vo::CameraFramingConfig>,
    ) -> Self {
        Self {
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

    /// Set the full `CameraTimeline` (phases + animated ranges) written to
    /// the standalone camera manifest alongside the flat keyframe list.
    #[must_use]
    pub fn with_camera_timeline(
        self,
        timeline: Option<crate::taxonomy_animator_camera_vo::CameraTimeline>,
    ) -> Self {
        Self {
            camera_timeline: timeline,
            ..self
        }
    }

    /// Set the authoritative 3D-layer whitelist produced by the camera
    /// projection capability.
    #[must_use]
    pub fn with_camera_three_d_layers(self, three_d_layers: Vec<String>) -> Self {
        Self {
            camera_three_d_layers: three_d_layers,
            ..self
        }
    }

    /// Set the pre-built brush-manifest payload produced by the brush path
    /// capability (`build_brush_manifest`).
    #[must_use]
    pub fn with_brush_manifest_build(self, build: Option<BrushManifestBuildVO>) -> Self {
        Self {
            brush_manifest_build: build,
            ..self
        }
    }

    /// Set the pre-built drag-manifest payload produced by the drag path
    /// capability (`build_drag_manifest`).
    #[must_use]
    pub fn with_drag_manifest_build(self, build: Option<DragManifestBuildVO>) -> Self {
        Self {
            drag_manifest_build: build,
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

/// End-to-end camera-manifest build result owned by the camera projection
/// capability. Carries every piece the manifest writer needs to serialise
/// `camera-manifest.json`: framing geometry, sparse keyframes, the full
/// `CameraTimeline`, and the authoritative 3D-layer whitelist.
///
/// Produced by `ICameraProjectionProtocol::build_camera_manifest`; consumed by
/// `AnimatorManifestVO` (in-memory) and `IManifestWriterProtocol`
/// (serialisation). The runner stays agnostic to how these are computed.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct CameraManifestBuildVO {
    /// Camera framing geometry used to compute the track.
    pub framing: crate::taxonomy_animator_canvas_vo::CameraFramingConfig,
    /// Sparse, target-based camera transform keyframes (position, rotation,
    /// zoom) for the standalone camera-manifest.json.
    pub camera_transform_keyframes:
        Vec<crate::taxonomy_animator_camera_vo::CameraTransformKeyframe>,
    /// Full `CameraTimeline` (5 phases + animated ranges) written to the
    /// standalone camera-manifest.json alongside the flat keyframe list,
    /// making the document human/AI-readable.
    pub camera_timeline: crate::taxonomy_animator_camera_vo::CameraTimeline,
    /// Authoritative set of layer names that MUST have `threeD` + `motionBlur`
    /// enabled in EffectCraft so the 3D camera frames/spotlights the design.
    pub three_d_layers: Vec<String>,
}

/// End-to-end brush-manifest build result owned by the brush path capability.
///
/// Carries the per-layer brush entries that the manifest writer serialises
/// into `brush-manifest.json` (root key `brush_layers`): a map keyed by
/// layer name, where each value is a [`SimpleLayerVO`] holding the layer's
/// animation type, source direction and the sparse keyframe list.
///
/// Produced by `IAnimateBrushProtocol::build_brush_manifest`; consumed by
/// `AnimatorManifestVO` (in-memory) and `IManifestWriterProtocol`
/// (serialisation). The runner stays agnostic to how the entries are built.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct BrushManifestBuildVO {
    /// Per-layer brush entries in the exact JSON shape the standalone
    /// `brush-manifest.json` document carries.
    pub entries: Vec<SimpleLayerVO>,
}

/// End-to-end drag-manifest build result owned by the drag path capability.
///
/// Carries the per-layer drag entries that the manifest writer serialises
/// into `drag-manifest.json` (root key `drag_layers`): a map keyed by
/// layer name, where each value is a [`SimpleLayerVO`] holding the layer's
/// animation type, source direction and the sparse keyframe list.
///
/// Produced by `IDragPathGeneratorProtocol::build_drag_manifest`; consumed
/// by `AnimatorManifestVO` (in-memory) and `IManifestWriterProtocol`
/// (serialisation). The runner stays agnostic to how the entries are built.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct DragManifestBuildVO {
    /// Per-layer drag entries in the exact JSON shape the standalone
    /// `drag-manifest.json` document carries.
    pub entries: Vec<SimpleLayerVO>,
}

/// Position triple for a sparse keyframe in the simplified brush/drag manifest.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct SimplePositionVO {
    pub x: f64,
    pub y: f64,
    pub z: f64,
}

/// Sparse keyframe for the simplified brush/drag manifest.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct SimpleKeyframeVO {
    pub frame: i64,
    pub opacity: f64,
    pub scale: f64,
    pub position: SimplePositionVO,
}

/// Simplified per-layer entry for the brush/drag manifest.
///
/// One entry per layer. The manifest writer keys the entries by `name`.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct SimpleLayerVO {
    pub name: String,
    pub layer_id: String,
    pub animation_type: AnimationTypeVO,
    pub direction: Option<String>,
    #[serde(default, skip_serializing_if = "Option::is_none")]
    pub brush_stroke: Option<psd_shared::taxonomy_common_vo::BrushStrokeVO>,
    pub keyframes: Vec<SimpleKeyframeVO>,
}

/// Typed root of `brush-manifest.json` (written by `ManifestWriter::create_brush_manifest`).
///
/// Deserialise the file directly with `serde_json::from_reader` /
/// `from_str` instead of re-parsing it field-by-field downstream.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct BrushManifestVO {
    /// Map keyed by layer `name` (the PSD layer display name).
    #[serde(default)]
    pub brush_layers: std::collections::BTreeMap<String, SimpleLayerVO>,
}

/// Typed root of `drag-manifest.json` (written by `ManifestWriter::create_drag_manifest`).
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct DragManifestVO {
    /// Map keyed by layer `name` (the PSD layer display name).
    #[serde(default)]
    pub drag_layers: std::collections::BTreeMap<String, SimpleLayerVO>,
}

/// Shared contract for the standalone camera manifest.
#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct CameraManifestVO {
    /// Camera position keys; absent or malformed arrays are ignored by consumers.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub camera_keyframes: Option<Vec<CameraManifestKeyframeVO>>,
    /// Names of PSD and generated layers which participate in the 3D camera.
    #[serde(skip_serializing_if = "Option::is_none")]
    pub three_d_layers: Option<Vec<String>>,
}

impl<'de> Deserialize<'de> for CameraManifestVO {
    fn deserialize<D: serde::Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        let mut object = serde_json::Map::<String, serde_json::Value>::deserialize(deserializer)?;
        let camera_keyframes = object
            .remove("camera_keyframes")
            .map(deserialize_camera_keys)
            .transpose()
            .map_err(serde::de::Error::custom)?
            .flatten();
        let three_d_layers = object
            .remove("three_d_layers")
            .map(deserialize_camera_layers)
            .transpose()
            .map_err(serde::de::Error::custom)?
            .flatten();
        Ok(Self {
            camera_keyframes,
            three_d_layers,
        })
    }
}

/// A camera manifest key. The optional position preserves legacy no-op keys.
#[derive(Debug, Clone, PartialEq, Serialize)]
pub struct CameraManifestKeyframeVO {
    pub frame: u64,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub camera_timeline: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub position: Option<CameraManifestPositionVO>,
}

/// Position offset from the composition center.
#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
pub struct CameraManifestPositionVO {
    pub x: f64,
    pub y: f64,
    pub z: f64,
}

// Older manifests tolerate malformed key fields, defaulting invalid frame/axes
// to zero and skipping keys with no position. Preserve that boundary behavior.
fn deserialize_camera_keys<'de, D: serde::Deserializer<'de>>(
    deserializer: D,
) -> Result<Option<Vec<CameraManifestKeyframeVO>>, D::Error> {
    let value = serde_json::Value::deserialize(deserializer)?;
    Ok(value.as_array().map(|keys| {
        keys.iter()
            .map(|entry| {
                let position = entry.get("position").map(|position| {
                    let axis = |name| {
                        position
                            .get(name)
                            .and_then(serde_json::Value::as_f64)
                            .unwrap_or(0.0)
                    };
                    CameraManifestPositionVO {
                        x: axis("x"),
                        y: axis("y"),
                        z: axis("z"),
                    }
                });
                CameraManifestKeyframeVO {
                    frame: entry
                        .get("frame")
                        .and_then(serde_json::Value::as_u64)
                        .unwrap_or(0),
                    camera_timeline: entry
                        .get("camera_timeline")
                        .and_then(serde_json::Value::as_str)
                        .map(str::to_owned),
                    position,
                }
            })
            .collect()
    }))
}

fn deserialize_camera_layers<'de, D: serde::Deserializer<'de>>(
    deserializer: D,
) -> Result<Option<Vec<String>>, D::Error> {
    let value = serde_json::Value::deserialize(deserializer)?;
    Ok(value.as_array().map(|layers| {
        layers
            .iter()
            .filter_map(|layer| layer.as_str().map(str::to_owned))
            .collect()
    }))
}
