//! Camera value objects owned by the Animator crate.
//!
//! Provides deterministic camera state, keyframe motion, timeline metadata,
//! and projection constants consumed by compositor camera adapters.

use crate::taxonomy_animator_constant::{DEFAULT_CAMERA_DISTANCE, DEFAULT_FOCAL_LENGTH};
use psd_shared::{Vector3, as_float};
use serde::{Deserialize, Serialize};
use serde_json::Value;

/// Default plane center for full-frame camera projection (origin in scene space).
pub const DEFAULT_PLANE_CENTER: Vector3 = Vector3 {
    x: 0.0,
    y: 0.0,
    z: 0.0,
};

/// Perspective camera state used for one rendered frame.
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct CameraState {
    /// Camera world position.
    pub position: Vector3,
    /// Look-at target.
    pub target: Vector3,
    /// World up direction.
    pub up: Vector3,
    /// Focal length in millimetres.
    pub focal_length: f32,
    /// Near clip plane distance.
    pub near_clip: f32,
    /// Far clip plane distance.
    pub far_clip: f32,
}

impl CameraState {
    /// Neutral front-facing camera centered on the origin.
    #[must_use]
    pub fn canonical() -> Self {
        Self {
            position: Vector3::new(0.0, 0.0, DEFAULT_CAMERA_DISTANCE),
            target: Vector3::default(),
            up: Vector3::new(0.0, 1.0, 0.0),
            focal_length: DEFAULT_FOCAL_LENGTH,
            near_clip: 10.0,
            far_clip: 10_000.0,
        }
    }

    /// Neutral front-facing camera at an explicit distance and focal length.
    #[must_use]
    pub fn canonical_with(distance: f32, focal_length: f32, far_clip: f32) -> Self {
        Self {
            position: Vector3::new(0.0, 0.0, distance),
            target: Vector3::default(),
            up: Vector3::new(0.0, 1.0, 0.0),
            focal_length,
            near_clip: 10.0,
            far_clip,
        }
    }

    /// Validate invariants.
    #[must_use]
    pub fn is_valid(&self) -> bool {
        self.focal_length > 0.0 && self.near_clip > 0.0 && self.far_clip > self.near_clip
    }
}

impl Default for CameraState {
    fn default() -> Self {
        Self::canonical()
    }
}

/// One After Effects-style camera pose keyframe.
#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct CameraKeyframe {
    /// Frame index this pose applies to.
    pub frame_index: usize,
    /// Horizontal pan in scene units.
    pub pan_x: f32,
    /// Vertical pan in scene units.
    pub pan_y: f32,
    /// Pitch tilt in degrees.
    pub tilt_x_degrees: f32,
    /// Yaw tilt in degrees.
    pub tilt_y_degrees: f32,
    /// Zoom factor (distance divisor).
    pub zoom: f32,
}

impl CameraKeyframe {
    /// Construct a keyframe, validating invariants.
    pub fn new(
        frame_index: usize,
        pan_x: f32,
        pan_y: f32,
        tilt_x_degrees: f32,
        tilt_y_degrees: f32,
        zoom: f32,
    ) -> Result<Self, String> {
        if !pan_x.is_finite()
            || !pan_y.is_finite()
            || !tilt_x_degrees.is_finite()
            || !tilt_y_degrees.is_finite()
            || !zoom.is_finite()
        {
            return Err("Camera keyframe values must be finite".to_owned());
        }
        if zoom <= 0.0 {
            return Err("Camera keyframe zoom must be positive".to_owned());
        }
        Ok(Self {
            frame_index,
            pan_x,
            pan_y,
            tilt_x_degrees,
            tilt_y_degrees,
            zoom,
        })
    }
}

/// Transform keyframe for a 3D camera: position, target, up, pan/tilt, zoom.
///
/// Represents the camera's world-space transformation applied at a frame:
/// - `position` – camera world position (scene coordinates)
/// - `target`   – look-at target point (where the camera points)
/// - `up`       – local up vector
/// - `pan_x/pan_y` – horizontal pan (scene units)
/// - `tilt_x_degrees/tilt_y_degrees` – pitch/yaw (rotation around vertical axis)
/// - `zoom`     – effective focal distance divisor (scale)
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct CameraTransformParams {
    /// Horizontal pan in scene units.
    pub pan_x: f32,
    /// Vertical pan in scene units.
    pub pan_y: f32,
    /// Pitch tilt in degrees.
    pub tilt_x_degrees: f32,
    /// Yaw tilt in degrees.
    pub tilt_y_degrees: f32,
    /// Zoom factor (distance divisor).
    pub zoom: f32,
}

impl Default for CameraTransformParams {
    fn default() -> Self {
        Self {
            pan_x: 0.0,
            pan_y: 0.0,
            tilt_x_degrees: 0.0,
            tilt_y_degrees: 0.0,
            zoom: 1.0,
        }
    }
}

#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
pub struct CameraTransformKeyframe {
    /// Frame index this pose applies to.
    pub frame_index: usize,
    /// World position of the camera.
    pub position: Vector3,
    /// Look-at target point.
    pub target: Vector3,
    /// Local up direction.
    pub up: Vector3,
    /// Horizontal pan in scene units.
    pub pan_x: f32,
    /// Vertical pan in scene units.
    pub pan_y: f32,
    /// Pitch tilt in degrees.
    pub tilt_x_degrees: f32,
    /// Yaw tilt in degrees.
    pub tilt_y_degrees: f32,
    /// Zoom factor (distance divisor).
    pub zoom: f32,
}

/// Nested `{x, y}` rotation object emitted for camera sidecar manifests.
#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
pub(crate) struct CameraRotationJson {
    /// Pitch (tilt) in degrees.
    x: f32,
    /// Yaw in degrees.
    y: f32,
}

/// Nested `{x, y}` pan object emitted for camera sidecar manifests.
#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
pub(crate) struct CameraPanJson {
    /// Horizontal pan in scene units.
    x: f32,
    /// Vertical pan in scene units.
    y: f32,
}

/// Wire form of [`CameraTransformKeyframe`] used by camera sidecar manifests.
///
/// The nested `rotation`/`pan` objects are derived from the struct's flat
/// tilt/pan fields so the on-disk key names stay stable; the struct's public
/// fields are untouched.
#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
pub(crate) struct CameraTransformKeyframeJson {
    /// Frame index this pose applies to.
    frame: usize,
    /// World position of the camera.
    position: Vector3,
    /// Look-at target point.
    target: Vector3,
    /// Local up direction.
    up: Vector3,
    /// Pitch/yaw rotation in degrees.
    rotation: CameraRotationJson,
    /// Horizontal/vertical pan in scene units.
    pan: CameraPanJson,
    /// Zoom factor (distance divisor).
    scale: f32,
}

impl From<&CameraTransformKeyframe> for CameraTransformKeyframeJson {
    fn from(keyframe: &CameraTransformKeyframe) -> Self {
        Self {
            frame: keyframe.frame_index,
            position: keyframe.position,
            target: keyframe.target,
            up: keyframe.up,
            rotation: CameraRotationJson {
                x: keyframe.tilt_x_degrees,
                y: keyframe.tilt_y_degrees,
            },
            pan: CameraPanJson {
                x: keyframe.pan_x,
                y: keyframe.pan_y,
            },
            scale: keyframe.zoom,
        }
    }
}

impl CameraTransformKeyframe {
    /// Construct a keyframe, validating invariants.
    pub fn new(
        frame_index: usize,
        position: Vector3,
        target: Vector3,
        up: Vector3,
        framing: CameraTransformParams,
    ) -> Result<Self, String> {
        if !framing.pan_x.is_finite()
            || !framing.pan_y.is_finite()
            || !framing.tilt_x_degrees.is_finite()
            || !framing.tilt_y_degrees.is_finite()
            || !framing.zoom.is_finite()
        {
            return Err("Camera keyframe values must be finite".to_owned());
        }
        if framing.zoom <= 0.0 {
            return Err("Camera keyframe zoom must be positive".to_owned());
        }
        Ok(Self {
            frame_index,
            position,
            target,
            up,
            pan_x: framing.pan_x,
            pan_y: framing.pan_y,
            tilt_x_degrees: framing.tilt_x_degrees,
            tilt_y_degrees: framing.tilt_y_degrees,
            zoom: framing.zoom,
        })
    }
}

/// Ordered camera keyframes with deterministic linear interpolation.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
pub struct CameraMotion {
    /// Keyframes sorted by frame index.
    pub keyframes: Vec<CameraKeyframe>,
}

impl CameraMotion {
    /// Construct a validated motion sequence.
    pub fn new(keyframes: Vec<CameraKeyframe>) -> Result<Self, String> {
        if keyframes.is_empty() {
            return Err("Camera motion requires at least one keyframe".to_owned());
        }
        let frame_indices: Vec<usize> = keyframes.iter().map(|k| k.frame_index).collect();
        let mut sorted = frame_indices.clone();
        sorted.sort_unstable();
        if frame_indices != sorted {
            return Err("Camera keyframes must be sorted by frame index".to_owned());
        }
        let mut unique = frame_indices.clone();
        unique.dedup();
        if unique.len() != frame_indices.len() {
            return Err("Camera keyframe frame indices must be unique".to_owned());
        }
        Ok(Self { keyframes })
    }

    /// Sample camera parameters at the requested frame index (linear).
    #[must_use]
    pub fn sample(&self, frame_index: usize) -> CameraKeyframe {
        if self.keyframes.is_empty() {
            return CameraKeyframe {
                frame_index,
                ..Default::default()
            };
        }
        if frame_index <= self.keyframes[0].frame_index {
            return self.keyframes[0];
        }
        if let Some(last) = self.keyframes.last()
            && frame_index >= last.frame_index
        {
            return *last;
        }
        for window in self.keyframes.windows(2) {
            let (start, end) = (window[0], window[1]);
            if start.frame_index <= frame_index && frame_index <= end.frame_index {
                return Self::interpolate_pair(start, end, frame_index);
            }
        }
        CameraKeyframe {
            frame_index,
            ..Default::default()
        }
    }

    fn interpolate_pair(
        start: CameraKeyframe,
        end: CameraKeyframe,
        frame_index: usize,
    ) -> CameraKeyframe {
        let span = (end.frame_index - start.frame_index) as f32;
        let fraction = if span <= 0.0 {
            0.0
        } else {
            (frame_index - start.frame_index) as f32 / span
        };
        CameraKeyframe {
            frame_index,
            pan_x: start.pan_x + (end.pan_x - start.pan_x) * fraction,
            pan_y: start.pan_y + (end.pan_y - start.pan_y) * fraction,
            tilt_x_degrees: start.tilt_x_degrees
                + (end.tilt_x_degrees - start.tilt_x_degrees) * fraction,
            tilt_y_degrees: start.tilt_y_degrees
                + (end.tilt_y_degrees - start.tilt_y_degrees) * fraction,
            zoom: start.zoom + (end.zoom - start.zoom) * fraction,
        }
    }
}

/// Scene-scoped animated-layer timeline sampled by every frame's camera.
///
/// `animated` holds `(manifest index, start, end)` for every layer whose
/// `animation_type` is not `none`; `final_*` carries the last shot's range
/// the outro pull-back derives from.
#[derive(Debug, Clone, Default, PartialEq, Serialize, Deserialize)]
pub struct CameraTimeline {
    /// `(manifest index, start frame, end frame)` per animated layer.
    pub animated: Vec<(usize, usize, usize)>,
    /// End frame of the last shot; `None` when no layer animates.
    pub final_end_frame: Option<usize>,
    /// Manifest index of the layer ending last.
    pub final_layer_idx: usize,
    /// Visible range of the last shot.
    pub final_layer_range: Option<(usize, usize)>,
}

impl CameraTimeline {
    /// Parse animation types and visible ranges once for a whole scene.
    #[must_use]
    pub fn from_manifest_layers(manifest_layers: &[Value]) -> Self {
        let mut animated: Vec<(usize, usize, usize)> = Vec::new();
        for (idx, layer) in manifest_layers.iter().enumerate() {
            let animation_type = layer
                .get("animation_type")
                .and_then(Value::as_str)
                .unwrap_or("none")
                .to_lowercase();
            if animation_type != "none" {
                let range = layer
                    .get("visible_range")
                    .cloned()
                    .unwrap_or(serde_json::json!([0, 999999]));
                let mut pair = (0usize, 999999usize);
                if let Some(arr) = range.as_array()
                    && arr.len() == 2
                {
                    pair = (
                        as_float(arr.first(), 0.0) as usize,
                        as_float(arr.get(1), 999999.0) as usize,
                    );
                }
                animated.push((idx, pair.0, pair.1));
            }
        }
        let final_end_frame = animated.iter().map(|(_, _, end)| *end).max();
        let final_layer_idx = animated
            .iter()
            .find(|(_, _, end)| Some(*end) == final_end_frame)
            .map_or_else(
                || animated.last().map_or(0, |(idx, _, _)| *idx),
                |(idx, _, _)| *idx,
            );
        let final_layer_range = if !animated.is_empty() {
            manifest_layers
                .get(final_layer_idx)
                .and_then(|layer| layer.get("visible_range"))
                .and_then(Value::as_array)
                .filter(|arr| arr.len() == 2)
                .map(|arr| {
                    (
                        as_float(arr.first(), 0.0) as usize,
                        as_float(arr.get(1), 999999.0) as usize,
                    )
                })
        } else {
            None
        };
        Self {
            animated,
            final_end_frame,
            final_layer_idx,
            final_layer_range,
        }
    }
}
