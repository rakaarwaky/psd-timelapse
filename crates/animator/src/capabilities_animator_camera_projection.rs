//! Camera projection capability implementation for Animator.
//!
//! Provides deterministic camera state computation and world-space anchoring
/// that downstream EffectCraft adapters consume.
use crate::contract_animator_protocol::ICameraProjectionProtocol;
use crate::taxonomy_animator_camera_vo::{CameraMotion, CameraState, CameraTransformKeyframe};
use crate::taxonomy_animator_canvas_vo::CameraFramingConfig;
use crate::taxonomy_animator_constant::{
    DEFAULT_CAMERA_DISTANCE, DEFAULT_FOCAL_LENGTH, OUTPUT_SIZE_ERROR,
};
use crate::taxonomy_animator_error::AnimatorDomainError;
use crate::utility_animator_camera_projection::{
    compute_frame_camera_state as compute_cam, plane_scale_for_full_frame,
    world_anchor_for_output_point,
};
use crate::utility_animator_silk_easing::silk_ease_f32;
use psd_shared::{Vector3, validate_positive_size};
use serde_json::Value;
use std::collections::HashMap;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that computes camera state from framing config, manifest layers,
/// and animator keyframes.
#[derive(Debug, Clone, Copy)]
pub struct CapabilitiesCameraProjection {
    /// Default camera distance.
    pub default_distance: f32,
    /// Default focal length.
    pub default_focal_length: f32,
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl ICameraProjectionProtocol for CapabilitiesCameraProjection {
    fn compute_frame_camera_transform(
        &self,
        manifest_layers: &[Value],
        layer_images: &HashMap<String, ((u32, u32, u32, u32), std::sync::Arc<image::RgbaImage>)>,
        animator_layers: &HashMap<String, Value>,
        frame_index: usize,
        framing: &CameraFramingConfig,
        timeline: Option<&crate::taxonomy_animator_camera_vo::CameraTimeline>,
    ) -> Result<CameraTransformKeyframe, AnimatorDomainError> {
        let resolved_framing = CameraFramingConfig {
            target_center: if framing.target_center.0 > 0.0 && framing.target_center.1 > 0.0 {
                framing.target_center
            } else {
                (
                    crate::taxonomy_animator_constant::CANVAS_CENTER_X,
                    crate::taxonomy_animator_constant::CANVAS_CENTER_Y,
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
        let state = compute_cam(
            manifest_layers,
            layer_images,
            animator_layers,
            frame_index,
            &resolved_framing,
            silk_ease_f32,
            timeline,
        );
        let zoom = resolved_framing.camera_distance / state.position.z.max(1e-6);
        Ok(CameraTransformKeyframe {
            frame_index,
            position: state.position,
            target: state.target,
            up: state.up,
            // Pan fields track the camera position offset; the look-at
            // target is fixed at the scene origin after DF-043 fix.
            pan_x: state.position.x,
            pan_y: state.position.y,
            tilt_x_degrees: 0.0,
            tilt_y_degrees: 0.0,
            zoom: zoom.clamp(1e-6, f32::MAX),
        })
    }

    fn camera_transform_from_motion(
        &self,
        frame_index: usize,
        motion: &CameraMotion,
        output_size: (u32, u32),
    ) -> Result<CameraTransformKeyframe, AnimatorDomainError> {
        validate_positive_size(
            (output_size.0 as f32, output_size.1 as f32),
            OUTPUT_SIZE_ERROR,
        )
        .map_err(|msg| {
            AnimatorDomainError::from(crate::taxonomy_animator_error::AnimatorManifestError::new(
                msg,
            ))
        })?;
        let pose = motion.sample(frame_index);
        // Pan fields carry the camera position offset; the look-at target
        // stays fixed at the scene origin so the view rotates (parallax).
        let target = Vector3::new(0.0, 0.0, 0.0);
        let distance = self.default_distance / pose.zoom;
        let pitch = pose
            .tilt_x_degrees
            .to_radians()
            .clamp((-89.0f32).to_radians(), 89.0f32.to_radians());
        let yaw = pose.tilt_y_degrees.to_radians();
        let horizontal_distance = distance * pitch.cos();
        let offset = Vector3::new(
            horizontal_distance * yaw.sin(),
            distance * pitch.sin(),
            horizontal_distance * yaw.cos(),
        );
        // The pan x/y offset is part of the camera position: the camera
        // sits at the pan point and looks back at the fixed origin.
        let position = Vector3::new(
            target.x + pose.pan_x + offset.x,
            target.y + pose.pan_y + offset.y,
            target.z + offset.z,
        );
        Ok(CameraTransformKeyframe {
            frame_index,
            position,
            target,
            up: Vector3::new(0.0, pitch.cos(), pitch.sin()),
            pan_x: pose.pan_x,
            pan_y: pose.pan_y,
            tilt_x_degrees: pose.tilt_x_degrees,
            tilt_y_degrees: pose.tilt_y_degrees,
            zoom: pose.zoom,
        })
    }

    fn world_anchor_for_output_point(
        &self,
        output_size: (u32, u32),
        output_point: (f32, f32),
        camera: &CameraState,
        plane_z: f32,
    ) -> Vector3 {
        world_anchor_for_output_point(output_size, output_point, camera, plane_z)
    }

    fn plane_scale_for_full_frame(
        &self,
        output_size: (u32, u32),
        camera: &CameraState,
        plane_z: f32,
        plane_center: Option<Vector3>,
        margin: f32,
    ) -> Result<f32, AnimatorDomainError> {
        let (width, height) = output_size;
        if width == 0 || height == 0 {
            return Err(AnimatorDomainError::from(
                crate::taxonomy_animator_error::AnimatorManifestError::new(
                    "Output size must be positive",
                ),
            ));
        }
        let result = plane_scale_for_full_frame(output_size, camera, plane_z, plane_center, margin);
        result.map_err(|msg| {
            AnimatorDomainError::from(crate::taxonomy_animator_error::AnimatorManifestError::new(
                msg,
            ))
        })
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
