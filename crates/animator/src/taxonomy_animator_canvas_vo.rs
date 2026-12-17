//! Canvas mapping value objects owned by the Animator crate.
//!
//! Provides deterministic PSD-native-to-output-canvas transformations for layer
//! keyframes, brush/cursor overlays, and camera projection.

use psd_shared::{Vector3, as_float};
use serde::{Deserialize, Serialize};
use serde_json::Value;

use crate::taxonomy_animator_camera_vo::CameraState;
use crate::taxonomy_animator_constant::{
    CANONICAL_ANIMATOR_HEIGHT, CANONICAL_ANIMATOR_WIDTH, SAFE_ZONE_FIT_FACTOR, SENSOR_HEIGHT_MM,
};

/// Axis-aligned rectangle in canvas coordinates.
#[derive(Debug, Clone, Copy, Default, PartialEq, PartialOrd, Serialize, Deserialize)]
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
#[derive(Debug, Clone, Copy, PartialEq, PartialOrd, Serialize, Deserialize)]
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
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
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
    /// Animator motion keyframe x,y are explicit per-frame positions in Base Canvas
    /// Coordinates — absolute pixels. Only `drag` layers translate their plane;
    /// brush layers reveal in place and their motion keyframes describe the sweep
    /// frontier, so non-drag types return a zero delta for both consumers.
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
    /// pixels-per-scene is non-positive.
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

/// Camera framing geometry parameters grouped for frame camera state computation.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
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
