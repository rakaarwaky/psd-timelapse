//! Canvas mapping value objects owned by the Animator crate.
//!
//! Provides deterministic PSD-native-to-output-canvas transformations for layer
//! keyframes, brush/cursor overlays, and camera projection.

use serde::{Deserialize, Serialize};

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

/// Camera framing geometry parameters grouped for frame camera state computation.
#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub struct CameraFramingConfig {
    /// Native scene `(width, height)`.
    pub scene_size: (u32, u32),
    /// Native scene `(origin_x, origin_y)` — signed: PSD layers routinely
    /// extend past the canvas origin, so negative offsets must be preserved
    /// (an unsigned cast would silently clamp them to `(0, 0)`).
    pub scene_origin: (i32, i32),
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
