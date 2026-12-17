//! Project every independent compositor plane through one perspective camera.
//!
//! Thin adapter delegating to the Animator camera-projection capability
//! (move-not-copy, AES305). The compositor keeps its own trait boundary
//! (`ICameraProjectionProtocol`) and error type (`CompositorDomainError`),
//! while the actual camera math lives in `psd_animator`.

use std::collections::HashMap;

use psd_animator::CapabilitiesCameraProjection as AnimatorCameraProjection;

use crate::contract_compositor_protocol::ICameraProjectionProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_scene_vo::{CameraState, Vector3};
use crate::taxonomy_compositor_vo::{CameraFramingConfig, CameraMotion, CameraTimeline};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Capability that projects every independent compositor plane through one
/// perspective camera, delegating all math to the Animator crate.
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
    ) -> Result<CameraState, CompositorDomainError> {
        let inner = AnimatorCameraProjection::with_defaults(
            self.default_distance,
            self.default_focal_length,
        );
        psd_animator::ICameraProjectionProtocol::compute_frame_camera_state(
            &inner,
            manifest_layers,
            layer_images,
            animator_layers,
            frame_index,
            framing,
            timeline,
        )
        .map_err(|e| CompositorDomainError::Validation(e.to_string()))
    }

    fn camera_state_from_motion(
        &self,
        frame_index: usize,
        motion: &CameraMotion,
        output_size: (u32, u32),
    ) -> Result<CameraState, CompositorDomainError> {
        let inner = AnimatorCameraProjection::with_defaults(
            self.default_distance,
            self.default_focal_length,
        );
        psd_animator::ICameraProjectionProtocol::camera_state_from_motion(
            &inner,
            frame_index,
            motion,
            output_size,
        )
        .map_err(|e| CompositorDomainError::Validation(e.to_string()))
    }

    fn world_anchor_for_output_point(
        &self,
        output_size: (u32, u32),
        output_point: (f32, f32),
        camera: &CameraState,
        plane_z: f32,
    ) -> Vector3 {
        let inner = AnimatorCameraProjection::new();
        psd_animator::ICameraProjectionProtocol::world_anchor_for_output_point(
            &inner,
            output_size,
            output_point,
            camera,
            plane_z,
        )
    }

    fn plane_scale_for_full_frame(
        &self,
        output_size: (u32, u32),
        camera: &CameraState,
        plane_z: f32,
        plane_center: Option<Vector3>,
        margin: f32,
    ) -> Result<f32, CompositorDomainError> {
        let inner = AnimatorCameraProjection::new();
        psd_animator::ICameraProjectionProtocol::plane_scale_for_full_frame(
            &inner,
            output_size,
            camera,
            plane_z,
            plane_center,
            margin,
        )
        .map_err(|e| CompositorDomainError::Validation(e.to_string()))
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
            default_distance: psd_animator::DEFAULT_CAMERA_DISTANCE,
            default_focal_length: psd_animator::DEFAULT_FOCAL_LENGTH,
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
