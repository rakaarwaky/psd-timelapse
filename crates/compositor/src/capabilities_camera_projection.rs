//! Project every independent compositor plane through one perspective camera.
//!
//! Mirrors `modules/compositor/src/capabilities_camera_projection.py`.
//! Forwards the scene-scoped `timeline` so per-frame sampling reuses the one
//! validated parse of the manifest instead of rebuilding it.

use std::collections::HashMap;

use crate::contract_compositor_protocol::ICameraProjectionProtocol;
use crate::taxonomy_compositor_cache_vo::validate_positive_size;
use crate::taxonomy_compositor_constant::{
    DEFAULT_CAMERA_DISTANCE, DEFAULT_FOCAL_LENGTH, DEFAULT_PLANE_CENTER, OUTPUT_SIZE_ERROR,
    SENSOR_HEIGHT_MM,
};
use crate::taxonomy_compositor_scene_vo::{CameraState, Vector3};
use crate::taxonomy_compositor_vo::{CameraFramingConfig, CameraMotion, CameraTimeline};
use crate::utility_camera_framing::{
    compute_frame_camera_state as compute_cam, world_anchor_for_output_point as world_anchor,
};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that projects every independent compositor plane through one perspective camera.
#[derive(Debug, Clone, Copy)]
pub struct CapabilitiesCameraProjection {
    /// Default camera distance.
    pub default_distance: f32,
    /// Default focal length.
    pub default_focal_length: f32,
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICameraProjectionProtocol for CapabilitiesCameraProjection {
    fn compute_frame_camera_state(
        &self,
        manifest_layers: &[serde_json::Value],
        layer_images: &crate::taxonomy_design_mockup_vo::LayerImageMap,
        animator_layers: &HashMap<String, serde_json::Value>,
        frame_index: usize,
        framing: &CameraFramingConfig,
        timeline: Option<&CameraTimeline>,
    ) -> Result<CameraState, crate::taxonomy_compositor_error::CompositorDomainError> {
        let resolved_framing = CameraFramingConfig {
            target_center: if framing.target_center.0 > 0.0 && framing.target_center.1 > 0.0 {
                framing.target_center
            } else {
                (
                    crate::taxonomy_compositor_constant::CANVAS_CENTER_X,
                    crate::taxonomy_compositor_constant::CANVAS_CENTER_Y,
                )
            },
            output_size: if framing.output_size.0 > 0 && framing.output_size.1 > 0 {
                framing.output_size
            } else {
                (1080, 1920)
            },
            focal_length: if framing.focal_length.is_finite() && framing.focal_length > 0.0 {
                framing.focal_length
            } else {
                self.default_focal_length
            },
            ..*framing
        };
        Ok(compute_cam(
            manifest_layers,
            layer_images,
            animator_layers,
            frame_index,
            &resolved_framing,
            ease_f32,
            timeline,
        ))
    }

    fn camera_state_from_motion(
        &self,
        frame_index: usize,
        motion: &CameraMotion,
        output_size: (u32, u32),
    ) -> Result<CameraState, crate::taxonomy_compositor_error::CompositorDomainError> {
        validate_positive_size(
            (output_size.0 as f32, output_size.1 as f32),
            OUTPUT_SIZE_ERROR,
        )?;
        let pose = motion.sample(frame_index);
        let target = Vector3::new(pose.pan_x, pose.pan_y, 0.0);
        let distance = self.default_distance / pose.zoom;
        let pitch = pose
            .tilt_x_degrees
            .to_radians()
            .clamp(-89.0_f32.to_radians(), 89.0_f32.to_radians());
        let yaw = pose.tilt_y_degrees.to_radians();
        let horizontal_distance = distance * pitch.cos();
        let offset = Vector3::new(
            horizontal_distance * yaw.sin(),
            distance * pitch.sin(),
            horizontal_distance * yaw.cos(),
        );
        Ok(CameraState {
            position: target.add(&offset),
            target,
            up: Vector3::new(0.0, pitch.cos(), pitch.sin()),
            focal_length: self.default_focal_length,
            near_clip: 10.0,
            far_clip: (distance * 20.0).max(10_000.0),
        })
    }

    fn world_anchor_for_output_point(
        &self,
        output_size: (u32, u32),
        output_point: (f32, f32),
        camera: &CameraState,
        plane_z: f32,
    ) -> Vector3 {
        world_anchor(output_size, output_point, camera, plane_z)
    }

    fn plane_scale_for_full_frame(
        &self,
        output_size: (u32, u32),
        camera: &CameraState,
        plane_z: f32,
        plane_center: Option<Vector3>,
        margin: f32,
    ) -> Result<f32, crate::taxonomy_compositor_error::CompositorDomainError> {
        let (width, height) = output_size;
        if width == 0 || height == 0 {
            return Err("Output size must be positive".into());
        }
        let plane_center = plane_center.unwrap_or(Vector3 {
            x: DEFAULT_PLANE_CENTER.0,
            y: DEFAULT_PLANE_CENTER.1,
            z: DEFAULT_PLANE_CENTER.2,
        });
        if margin < 1.0 {
            return Err("Full-frame plane margin must be at least one".into());
        }
        let depth = camera.position.z - plane_z;
        if depth <= 0.0 {
            return Err("Plane must be in front of the camera".into());
        }
        let field_of_view = 2.0 * (SENSOR_HEIGHT_MM / (2.0 * camera.focal_length)).atan();
        let visible_height = 2.0 * depth * (field_of_view / 2.0).tan();
        let visible_width = visible_height * width as f32 / height as f32;
        let offset_x = (plane_center.x - camera.position.x).abs();
        let offset_y = (plane_center.y - camera.position.y).abs();
        let required_height = visible_height + 2.0 * offset_y;
        let required_width = visible_width + 2.0 * offset_x;
        Ok((required_height / height as f32).max(required_width / width as f32) * margin)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl Default for CapabilitiesCameraProjection {
    fn default() -> Self {
        Self::new()
    }
}

impl CapabilitiesCameraProjection {
    /// Construct with defaults.
    #[must_use]
    pub const fn new() -> Self {
        Self {
            default_distance: DEFAULT_CAMERA_DISTANCE,
            default_focal_length: DEFAULT_FOCAL_LENGTH,
        }
    }

    /// Construct with custom defaults.
    #[must_use]
    pub const fn with_defaults(default_distance: f32, default_focal_length: f32) -> Self {
        Self {
            default_distance,
            default_focal_length,
        }
    }
}

/// Adapt the animator's `f64` silk-ease curve to the compositor's `f32` framing math.
fn ease_f32(progress: f32) -> f32 {
    psd_animator::silk_ease(f64::from(progress)) as f32
}
