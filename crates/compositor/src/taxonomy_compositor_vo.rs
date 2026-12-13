//! Consolidated taxonomy value objects for the compositor domain.
//!
//! Mirrors `modules/compositor/src/taxonomy_compositor_vo.py` — canvas/camera
//! mapping VOs, the scene-scoped camera timeline, the run-static scene
//! description, the AES402 request/response envelopes, and `InteractionSpriteVO`
//! (re-homed here from the renderer's taxonomy per §5 step 4 so `compositor`
//! carries zero `render` imports; `render` re-homes the same type into its own
//! taxonomy for its surface layer).

use std::collections::HashMap;
use std::path::{Path, PathBuf};

use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};
use serde_json::Value;

use crate::taxonomy_compositor_cache_vo::as_float;
use crate::taxonomy_compositor_constant::{
    CANONICAL_ANIMATOR_HEIGHT, CANONICAL_ANIMATOR_WIDTH, SAFE_ZONE_FIT_FACTOR, SENSOR_HEIGHT_MM,
};
use crate::taxonomy_compositor_scene_vo::{CameraState, SceneLayer, Vector3};

/// An RGBA colour fixture (`tuple[int, int, int, int]`).
pub type ColorTuple = [u8; 4];

/// Strip null-suffixed PSD layer names to their display form.
pub fn clean_layer_name(raw: &str) -> String {
    LayerName::clean(raw)
}

// ── Canvas Mapping & Camera Motion VOs ─────────────────────────────────────

/// Axis-aligned rectangle in canvas coordinates.
#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd)]
pub struct CanvasRect {
    /// Left edge.
    pub left: f32,
    /// Top edge.
    pub top: f32,
    /// Right edge.
    pub right: f32,
    /// Bottom edge.
    pub bottom: f32,
}

impl CanvasRect {
    /// Construct from edges.
    #[must_use]
    pub const fn new(left: f32, top: f32, right: f32, bottom: f32) -> Self {
        Self {
            left,
            top,
            right,
            bottom,
        }
    }

    /// Width (`right - left`).
    #[must_use]
    pub fn width(&self) -> f32 {
        self.right - self.left
    }

    /// Height (`bottom - top`).
    #[must_use]
    pub fn height(&self) -> f32 {
        self.bottom - self.top
    }
}

/// Shared native-scene to output transform for artwork and interaction overlays.
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd)]
pub struct ScreenSpaceTransform {
    /// Source-native bounds `(left, top, right, bottom)`.
    pub source_bounds: (f32, f32, f32, f32),
    /// Target safe rectangle `(left, top, right, bottom)`.
    pub safe_rect: (f32, f32, f32, f32),
    /// Output pixels per scene unit (fit factor already applied).
    pub pixels_per_scene: f32,
}

impl ScreenSpaceTransform {
    /// Construct a transform from source bounds and a safe rectangle.
    ///
    /// # Errors
    ///
    /// Returns `Err` when the fit factor is outside `(0, 1]` or either rectangle
    /// has non-positive dimensions.
    pub fn from_source_bounds(
        source_bounds: (f32, f32, f32, f32),
        safe_rect: (f32, f32, f32, f32),
        fit_factor: f32,
    ) -> Result<Self, String> {
        if fit_factor <= 0.0 || fit_factor > 1.0 {
            return Err("Fit factor must be in (0.0, 1.0]".to_owned());
        }
        let source_width = source_bounds.2 - source_bounds.0;
        let source_height = source_bounds.3 - source_bounds.1;
        let safe_width = safe_rect.2 - safe_rect.0;
        let safe_height = safe_rect.3 - safe_rect.1;
        if source_width <= 0.0 || source_height <= 0.0 {
            return Err("Source bounds must have positive dimensions".to_owned());
        }
        if safe_width <= 0.0 || safe_height <= 0.0 {
            return Err("Safe rectangle must have positive dimensions".to_owned());
        }
        Ok(Self {
            source_bounds,
            safe_rect,
            pixels_per_scene: (safe_width / source_width).min(safe_height / source_height)
                * fit_factor,
        })
    }

    /// Centre of the source bounds.
    #[must_use]
    pub fn source_center(&self) -> (f32, f32) {
        (
            (self.source_bounds.0 + self.source_bounds.2) / 2.0,
            (self.source_bounds.1 + self.source_bounds.3) / 2.0,
        )
    }

    /// Centre of the safe rectangle.
    #[must_use]
    pub fn target_center(&self) -> (f32, f32) {
        (
            (self.safe_rect.0 + self.safe_rect.2) / 2.0,
            (self.safe_rect.1 + self.safe_rect.3) / 2.0,
        )
    }

    /// Map native extracted-scene coordinates to the safe-zone output plane.
    #[must_use]
    pub fn native_to_output(&self, point: (f32, f32)) -> (f32, f32) {
        let source_center = self.source_center();
        let target_center = self.target_center();
        (
            target_center.0 + (point.0 - source_center.0) * self.pixels_per_scene,
            target_center.1 + (point.1 - source_center.1) * self.pixels_per_scene,
        )
    }

    /// Scale a native texture size using the same cursor/artwork transform.
    #[must_use]
    pub fn native_size_to_output(&self, size: (f32, f32)) -> (u32, u32) {
        (
            (size.0 * self.pixels_per_scene).round().max(1.0) as u32,
            (size.1 * self.pixels_per_scene).round().max(1.0) as u32,
        )
    }
}

/// Shared 9:16 mapping for extracted layers, UI, camera, and overlays.
#[derive(Debug, Clone, PartialEq)]
pub struct CanvasMapping {
    /// Output frame size in pixels.
    pub output_size: (u32, u32),
    /// Scene native size in pixels.
    pub scene_size: (u32, u32),
    /// Scene origin in canvas coordinates.
    pub scene_origin: (u32, u32),
    /// Document rectangle inside the output frame.
    pub document_rect: CanvasRect,
    /// Scene-fit scale into the document rectangle (safe zone applied).
    pub scene_fit_scale: f32,
}

impl CanvasMapping {
    /// Construct from scene bounds with an optional document rectangle.
    #[must_use]
    pub fn from_scene_bounds(
        output_size: (u32, u32),
        scene_size: (u32, u32),
        scene_origin: (u32, u32),
        document_rect: Option<CanvasRect>,
    ) -> Self {
        let (width, height) = output_size;
        let resolved_document_rect = document_rect.unwrap_or(CanvasRect {
            left: 0.0,
            top: 0.0,
            right: width as f32,
            bottom: height as f32,
        });
        let scene_fit_scale = (resolved_document_rect.width() / scene_size.0.max(1) as f32)
            .min(resolved_document_rect.height() / scene_size.1.max(1) as f32)
            * SAFE_ZONE_FIT_FACTOR;
        Self {
            output_size,
            scene_size,
            scene_origin,
            document_rect: resolved_document_rect,
            scene_fit_scale,
        }
    }

    /// Output width in pixels.
    #[must_use]
    pub fn output_width(&self) -> u32 {
        self.output_size.0
    }

    /// Output height in pixels.
    #[must_use]
    pub fn output_height(&self) -> u32 {
        self.output_size.1
    }

    /// World scale factor for UI elements at the reference plane.
    #[must_use]
    pub fn ui_scale(&self) -> f32 {
        self.safe_zone_world_scale(1.0, &CameraState::canonical(), 31.0)
    }

    /// World scale mapping output-sized (9:16) texture units to camera projection.
    #[must_use]
    pub fn output_plane_world_scale(&self, camera: Option<&CameraState>, plane_z: f32) -> f32 {
        let cam = camera.cloned().unwrap_or_else(CameraState::canonical);
        self.safe_zone_world_scale(1.0, &cam, plane_z)
    }

    /// Convert animator coordinates to scene delta.
    #[must_use]
    pub fn animator_delta(&self, point: (f32, f32)) -> (f32, f32) {
        let (scene_width, scene_height) = self.scene_size;
        (
            (point.0 - CANONICAL_ANIMATOR_WIDTH / 2.0) * scene_width as f32
                / CANONICAL_ANIMATOR_WIDTH,
            (point.1 - CANONICAL_ANIMATOR_HEIGHT / 2.0) * scene_height as f32
                / CANONICAL_ANIMATOR_HEIGHT,
        )
    }

    /// Map scene coordinates to output coordinates.
    #[must_use]
    pub fn scene_to_output(&self, point: (f32, f32)) -> (f32, f32) {
        let (origin_x, origin_y) = self.scene_origin;
        let (scene_width, scene_height) = self.scene_size;
        (
            self.document_rect.left
                + (point.0 - origin_x as f32) / scene_width.max(1) as f32
                    * self.document_rect.width(),
            self.document_rect.top
                + (point.1 - origin_y as f32) / scene_height.max(1) as f32
                    * self.document_rect.height(),
        )
    }

    /// Map output coordinates to scene coordinates.
    #[must_use]
    pub fn output_to_scene(&self, point: (f32, f32)) -> Vector3 {
        let (origin_x, origin_y) = self.scene_origin;
        Vector3::new(
            origin_x as f32
                + (point.0 - self.document_rect.left) / self.document_rect.width().max(1.0)
                    * self.scene_size.0 as f32,
            origin_y as f32
                + (point.1 - self.document_rect.top) / self.document_rect.height().max(1.0)
                    * self.scene_size.1 as f32,
            0.0,
        )
    }

    /// Map scene coordinates to world coordinates.
    #[must_use]
    pub fn scene_to_world(&self, point: (f32, f32)) -> Vector3 {
        let (origin_x, origin_y) = self.scene_origin;
        let (scene_width, scene_height) = self.scene_size;
        Vector3::new(
            (point.0 - origin_x as f32 - scene_width as f32 / 2.0) * self.scene_fit_scale,
            (scene_height as f32 / 2.0 - (point.1 - origin_y as f32)) * self.scene_fit_scale,
            0.0,
        )
    }

    /// Return a keyframe's Base Canvas pixel displacement from its layer bounds center.
    ///
    /// Contract (locked centrally — PRD 2.4 coordinate ownership): animator motion
    /// keyframe x,y are explicit per-frame positions in Base Canvas Coordinates —
    /// absolute PIXELS, never normalized fractions. Only `drag` layers translate
    /// their plane — a brush layer reveals in place and its motion keyframes
    /// describe the sweep frontier, not a displacement — so non-drag types return
    /// a zero delta for both consumers.
    ///
    /// # Errors
    ///
    /// Returns `Err` when a drag keyframe axis is not a finite Base Canvas pixel
    /// number (bool and non-numeric values are rejected; non-finite floats too).
    pub fn animator_keyframe_delta(
        &self,
        keyframe: &Value,
        manifest_layer: &Value,
    ) -> Result<(f32, f32), String> {
        let animation_type = manifest_layer
            .get("animation_type")
            .and_then(Value::as_str)
            .unwrap_or("none")
            .to_lowercase();
        if animation_type != "drag" {
            return Ok((0.0, 0.0));
        }
        let (center_x, center_y) = match manifest_layer.get("bounds") {
            Some(Value::Object(_)) => (
                as_float(manifest_layer.pointer("/bounds/x"), 0.0)
                    + as_float(manifest_layer.pointer("/bounds/width"), 0.0) / 2.0,
                as_float(manifest_layer.pointer("/bounds/y"), 0.0)
                    + as_float(manifest_layer.pointer("/bounds/height"), 0.0) / 2.0,
            ),
            _ => (0.0, 0.0),
        };
        Ok((
            Self::keyframe_axis_position(keyframe, "x", center_x)? - center_x,
            Self::keyframe_axis_position(keyframe, "y", center_y)? - center_y,
        ))
    }

    /// Validate one keyframe position axis as a finite Base Canvas pixel number.
    fn keyframe_axis_position(
        keyframe: &Value,
        axis: &str,
        bounds_center: f32,
    ) -> Result<f32, String> {
        let raw = keyframe.get(axis).unwrap_or(&Value::Null);
        let value = match raw {
            Value::Number(n) => n
                .as_f64()
                .ok_or_else(|| format!("Animator keyframe '{axis}' must be a number"))?
                as f32,
            Value::Null => bounds_center,
            other => {
                return Err(format!(
                    "Animator keyframe '{axis}' must be a Base Canvas pixel number, got {other}"
                ));
            }
        };
        if !value.is_finite() {
            return Err(format!(
                "Animator keyframe '{axis}' must be finite, got {value}"
            ));
        }
        Ok(value)
    }

    /// World scale mapping native scene units to the Photoshop safe zone.
    ///
    /// # Panics
    ///
    /// Panics when the reference plane is not in front of the camera or the
    /// pixels-per-scene is non-positive (mirrors the Python `ValueError` raise).
    #[must_use]
    pub fn safe_zone_world_scale(
        &self,
        pixels_per_scene: f32,
        camera: &CameraState,
        reference_plane_z: f32,
    ) -> f32 {
        assert!(
            pixels_per_scene > 0.0,
            "Safe-zone pixels-per-scene must be positive"
        );
        let depth = camera.position.z - reference_plane_z;
        assert!(
            depth > 0.0,
            "Reference plane must be in front of the camera"
        );
        let field_of_view = 2.0 * (SENSOR_HEIGHT_MM / (2.0 * camera.focal_length)).atan();
        let focal = 1.0 / (field_of_view / 2.0).tan();
        let pixels_per_world_unit = focal * self.output_height() as f32 / (2.0 * depth);
        pixels_per_scene / pixels_per_world_unit
    }

    /// Clip bounds in world coordinates.
    #[must_use]
    pub fn clip_bounds_world(&self, camera: Option<&CameraState>) -> (f32, f32, f32, f32) {
        let scale = self.output_plane_world_scale(camera, 31.0);
        (
            (self.document_rect.left - self.output_width() as f32 / 2.0) * scale,
            (self.output_height() as f32 / 2.0 - self.document_rect.bottom) * scale,
            (self.document_rect.right - self.output_width() as f32 / 2.0) * scale,
            (self.output_height() as f32 / 2.0 - self.document_rect.top) * scale,
        )
    }
}

/// One After Effects-style camera pose keyframe.
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd)]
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
    /// Construct a keyframe, validating the Python invariants.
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

impl Default for CameraKeyframe {
    /// Identity pose at frame 0 (Python dataclass defaults).
    fn default() -> Self {
        Self {
            frame_index: 0,
            pan_x: 0.0,
            pan_y: 0.0,
            tilt_x_degrees: 0.0,
            tilt_y_degrees: 0.0,
            zoom: 1.0,
        }
    }
}

/// Ordered camera keyframes with deterministic linear interpolation.
#[derive(Debug, Clone, PartialEq)]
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

impl CameraKeyframe {}

/// Scene-scoped animated-layer timeline sampled by every frame's camera.
///
/// `compute_frame_camera_state` used to re-parse every manifest layer's
/// animation type and visible range on each frame — an O(frames × layers)
/// rebuild. Building the validated timeline once (at scene preparation) and
/// passing it to per-frame sampling turns that into one parse per scene while
/// keeping random-access frame rendering identical.
///
/// `animated` holds `(manifest index, start, end)` for every layer whose
/// `animation_type` is not `none`; `final_*` carries the last shot's range the
/// outro pull-back derives from.
#[derive(Debug, Clone, Default, PartialEq)]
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

// ── Layer VOs ───────────────────────────────────────────────────────────────

/// One extracted root layer: stable id, pixels, visibility, and display name.
///
/// The extraction map values a raw image alongside its stable `layer_id` and
/// visibility flag so consumers can resolve by the Scripting manifest id and
/// skip hidden layers instead of failing.
#[derive(Debug, Clone, PartialEq)]
pub struct RootLayerRecord {
    /// Stable Scripting manifest id.
    pub layer_id: String,
    /// Bounding box `(left, top, right, bottom)`.
    pub bbox: (u32, u32, u32, u32),
    /// Decoded RGBA pixels.
    pub image: image::RgbaImage,
    /// Whether the source layer is visible.
    pub is_visible: bool,
    /// Display name.
    pub display_name: String,
}

/// Human-readable layer name value object.
#[derive(Debug, Clone, PartialEq, Eq, Hash, Default)]
pub struct LayerName {
    /// Raw layer name.
    pub value: String,
}

impl LayerName {
    /// Construct a layer name (empty / whitespace names become `"Unnamed"`).
    #[must_use]
    pub fn new(value: impl Into<String>) -> Self {
        let value: String = value.into();
        if value.trim().is_empty() {
            Self {
                value: "Unnamed".to_owned(),
            }
        } else {
            Self { value }
        }
    }

    /// Strip null-suffixed PSD layer names to their display form.
    #[must_use]
    pub fn clean(raw: &str) -> String {
        raw.split('\0').next().unwrap_or_default().to_owned()
    }

    /// The name whitespace-trimmed; the row owns the display cut.
    #[must_use]
    pub fn display_name(&self) -> String {
        self.value.trim().to_owned()
    }
}

// ── Visual & UI VOs ─────────────────────────────────────────────────────────

/// Run-static context for rendering cursor/brush interaction overlays.
#[derive(Debug, Clone)]
pub struct InteractionFrameContext {
    /// Output frame size in pixels.
    pub output_size: (u32, u32),
    /// Scene native size in pixels.
    pub scene_size: (u32, u32),
    /// Scene origin in canvas coordinates.
    pub scene_origin: (u32, u32),
    /// Document rectangle `(left, top, right, bottom)`.
    pub document_rect: (u32, u32, u32, u32),
    /// Directory holding the generated textures.
    pub texture_dir: PathBuf,
    /// Extracted layer pixels keyed by manifest id.
    pub layer_images: crate::taxonomy_design_mockup_vo::LayerImageMap,
    /// Scripting manifest layers.
    pub manifest_layers: Vec<Value>,
    /// Animator layers keyed by id.
    pub animator_layers: HashMap<String, Value>,
    /// Native-scene to output transform, when resolved.
    pub screen_transform: Option<ScreenSpaceTransform>,
    /// Shared canvas mapping, when resolved.
    pub canvas_mapping: Option<CanvasMapping>,
    /// Camera state, when the live per-frame planes are available.
    pub camera_state: Option<CameraState>,
    /// Live per-frame design planes by layer id; required together with
    /// `camera_state` so cursor/brush anchors project through the same camera.
    pub frame_planes: Option<HashMap<String, SceneLayer>>,
}

/// Two small interaction sprites: cursor arrow + brush ring (§5 step 4).
///
/// Re-homed here from `modules/renderer/src/taxonomy_renderer_vo.py:240` so
/// `compositor` carries zero `render` imports. Each sprite is a small opaque
/// image positioned in output-frame pixel coordinates. The GPU rasterizer draws
/// them as two small quads at the projected position; the CPU software
/// rasterizer composites them onto the canvas in memory.
#[derive(Debug, Clone, Default, PartialEq)]
pub struct InteractionSpriteVO {
    /// Cursor arrow sprite (96×96), when a cursor is visible.
    pub cursor_image: Option<image::RgbaImage>,
    /// Cursor sprite centre in output pixels.
    pub cursor_position: (f32, f32),
    /// Brush ring sprite, when a brush is active.
    pub brush_image: Option<image::RgbaImage>,
    /// Brush ring centre in output pixels.
    pub brush_position: (f32, f32),
    /// Brush ring radius in pixels.
    pub brush_radius: f32,
}

impl InteractionSpriteVO {
    /// Empty sprite set (no cursor, no brush).
    #[must_use]
    pub const fn empty() -> Self {
        Self {
            cursor_image: None,
            cursor_position: (0.0, 0.0),
            brush_image: None,
            brush_position: (0.0, 0.0),
            brush_radius: 0.0,
        }
    }

    /// Whether either sprite is present.
    #[must_use]
    pub fn is_empty(&self) -> bool {
        self.cursor_image.is_none() && self.brush_image.is_none()
    }
}

/// Immutable run-static scene description produced by `prepare_scene`.
#[derive(Debug, Clone, PartialEq)]
pub struct CompositedSceneVO {
    /// Validated absolute PSD source path.
    pub source_path: PathBuf,
    /// Scripting manifest path.
    pub scripting_manifest_path: PathBuf,
    /// Animator manifest path.
    pub animator_manifest_path: PathBuf,
    /// Total frames in the run.
    pub total_frames: u32,
    /// Frames per second.
    pub fps: f32,
    /// Output frame size in pixels.
    pub output_size: (u32, u32),
    /// Directory holding generated scene textures.
    pub scene_tex_dir: PathBuf,
    /// Scripting manifest layers.
    pub manifest_layers: Vec<Value>,
    /// Animator layers keyed by id.
    pub animator_layers: HashMap<String, Value>,
    /// Extracted layer pixels keyed by manifest id.
    pub layer_images: crate::taxonomy_design_mockup_vo::LayerImageMap,
    /// Document canvas size in pixels.
    pub canvas_size: (u32, u32),
    /// Scene origin in canvas coordinates.
    pub scene_origin: (u32, u32),
    /// Base design mockup planes.
    pub design_mockup_layers: Vec<SceneLayer>,
    /// Background plane composited behind everything.
    pub background_plane: SceneLayer,
    /// Document canvas plane.
    pub canvas_plane: SceneLayer,
    /// Runtime document rectangle `(left, top, right, bottom)`.
    pub runtime_document_rect: (u32, u32, u32, u32),
    /// Document rect in float canvas units.
    pub doc_canvas_rect: CanvasRect,
    /// Native-scene to output transform.
    pub screen_transform: ScreenSpaceTransform,
    /// Shared canvas mapping.
    pub mapping: CanvasMapping,
    /// Camera distance used for the scene.
    pub camera_distance: f32,
    /// Scene-fit scale into the document rectangle.
    pub scene_fit_scale: f32,
    /// UI world scale at the reference plane.
    pub ui_scale: f32,
}

impl CompositedSceneVO {
    /// Validate timeline and output invariants for one composited scene.
    pub fn validate(&self) -> Result<(), String> {
        if self.output_size.0 == 0 || self.output_size.1 == 0 {
            return Err("Composited scene output size must be positive".to_owned());
        }
        if self.total_frames == 0 {
            return Err("Composited scene requires a positive frame count".to_owned());
        }
        if self.fps <= 0.0 {
            return Err("Composited scene requires a positive frame rate".to_owned());
        }
        Ok(())
    }
}

// ── AES402 single-entry-point envelopes ────────────────────────────────────

/// Request verbs the Compositor aggregate dispatches on.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash)]
pub enum CompositorOperationVO {
    /// Plan manifests and resolve the run-static scene description.
    PrepareScene,
    /// Stream per-frame scene descriptors.
    IterFrames,
    /// Register a progress callback.
    SetProgressCallback,
    /// Request cancellation at the next safe boundary.
    Cancel,
    /// Query whether a video is actively processing.
    GetActive,
    /// Query the current pipeline stage.
    GetStage,
}

/// Progress callback: `(progress)` → caller.
pub type ProgressCallback = std::sync::Arc<dyn Fn(&PipelineProgress) + Send + Sync>;

/// One requested Compositor verb and its operands.
#[derive(Clone)]
pub struct CompositorRequestVO {
    /// Verb being requested.
    pub operation: CompositorOperationVO,
    /// PSD source path for `PrepareScene`.
    pub psd_path: Option<PathBuf>,
    /// Run work directory for `PrepareScene`.
    pub work_dir: Option<PathBuf>,
    /// Prepared scene for `IterFrames`.
    pub scene: Option<CompositedSceneVO>,
    /// Optional background name overriding the config for this run.
    pub background: Option<String>,
    /// Progress callback for `SetProgressCallback`.
    pub progress_callback: Option<ProgressCallback>,
}

impl std::fmt::Debug for CompositorRequestVO {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.debug_struct("CompositorRequestVO")
            .field("operation", &self.operation)
            .field("psd_path", &self.psd_path)
            .field("work_dir", &self.work_dir)
            .field("scene", &self.scene)
            .field("background", &self.background)
            .field(
                "progress_callback",
                &self.progress_callback.as_ref().map(|_| "<callback>"),
            )
            .finish()
    }
}

impl Default for CompositorRequestVO {
    fn default() -> Self {
        Self {
            operation: CompositorOperationVO::PrepareScene,
            psd_path: None,
            work_dir: None,
            scene: None,
            background: None,
            progress_callback: None,
        }
    }
}

/// Envelope wrapping the concrete value each Compositor verb returns.
#[derive(Debug, Clone)]
pub struct CompositorResponseVO {
    /// Verb that produced this response.
    pub operation: CompositorOperationVO,
    /// Prepared scene for `PrepareScene`.
    pub scene: Option<CompositedSceneVO>,
    /// Whether a video is actively processing (`GetActive`).
    pub active: bool,
    /// Current pipeline stage.
    pub stage: PipelineStage,
}

impl CompositorResponseVO {
    /// Construct a response for `operation`.
    #[must_use]
    pub fn new(operation: CompositorOperationVO) -> Self {
        Self {
            operation,
            scene: None,
            active: false,
            stage: PipelineStage::Idle,
        }
    }

    /// Attach the prepared scene.
    #[must_use]
    pub fn with_scene(mut self, scene: CompositedSceneVO) -> Self {
        self.scene = Some(scene);
        self
    }

    /// Attach the pipeline stage.
    #[must_use]
    pub fn with_stage(mut self, stage: PipelineStage) -> Self {
        self.stage = stage;
        self
    }

    /// Attach the active flag.
    #[must_use]
    pub fn with_active(mut self, active: bool) -> Self {
        self.active = active;
        self
    }
}

/// Path-string helper used by the planner VO (avoids `str(Path)` in the agent).
pub fn path_to_string(path: &Path) -> String {
    path.to_string_lossy().into_owned()
}

/// Extracted root layer bounding box and record pair.
pub type RootLayerEntry = ((u32, u32, u32, u32), RootLayerRecord);

/// Extracted root layer records keyed by manifest id.
pub type RootLayerRecordMap = HashMap<String, RootLayerEntry>;

/// Borrowed silhouette bounding box and image slice.
pub type SilhouetteLayerRef<'a> = ((u32, u32, u32, u32), &'a image::RgbaImage);

/// Camera framing geometry parameters grouped for `compute_frame_camera_state`.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct CameraFramingConfig {
    /// Native scene `(width, height)`.
    pub scene_size: (u32, u32),
    /// Native scene `(origin_x, origin_y)`.
    pub scene_origin: (u32, u32),
    /// Scene-to-world scale factor.
    pub scene_scale: f32,
    /// Default camera Z distance.
    pub camera_distance: f32,
    /// Target center `(x, y)` in output pixels.
    pub target_center: (f32, f32),
    /// Output frame `(width, height)` in pixels.
    pub output_size: (u32, u32),
    /// Camera focal length in millimetres.
    pub focal_length: f32,
}
