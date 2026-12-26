//! Camera projection capability implementation for Animator.
//!
//! Provides deterministic camera state computation and world-space anchoring
/// that downstream EffectCraft adapters consume.
use crate::contract_animator_protocol::ICameraProjectionProtocol;
use crate::taxonomy_animator_camera_vo::CameraTransformKeyframe;
use crate::taxonomy_animator_canvas_vo::CameraFramingConfig;
use crate::taxonomy_animator_constant::{DEFAULT_CAMERA_DISTANCE, DEFAULT_FOCAL_LENGTH};
use crate::taxonomy_animator_error::AnimatorDomainError;
use crate::utility_animator_camera_projection::compute_frame_camera_state as compute_cam;
use crate::utility_animator_silk_easing::silk_ease_f32;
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
        let transform = compute_cam(
            manifest_layers,
            layer_images,
            animator_layers,
            frame_index,
            &resolved_framing,
            silk_ease_f32,
            timeline,
        );
        Ok(transform)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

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

    /// Return the complete set of layer names that MUST have `threeD`
    /// enabled so the 3D camera can correctly frame/spotlight the design.
    ///
    /// Every manifest layer (animated and static alike) plus the
    /// brush-reveal capsule shape layers (`BrushReveal_{layer_id}`) is
    /// included — no exceptions. This is the single authoritative source
    /// for which layers participate in 3D, used to keep the camera
    /// consistent across PSD, brush-overlay, and mask-reveal layers.
    ///
    /// # Arguments
    /// * `manifest_layers` — the parsed scripting-manifest `layers` array.
    #[must_use]
    pub fn three_d_layer_names(manifest_layers: &[Value]) -> Vec<String> {
        let mut names: Vec<String> = Vec::new();
        let mut seen: std::collections::HashSet<String> = std::collections::HashSet::new();

        for layer in manifest_layers {
            let layer_id = layer.get("id").and_then(Value::as_str).unwrap_or_default();
            let layer_name = layer
                .get("name")
                .and_then(Value::as_str)
                .unwrap_or(layer_id);

            // 1) All manifest PSD layers (base + animated) get 3D so they
            //    follow the camera pan/zoom uniformly.
            if !layer_name.is_empty() && seen.insert(layer_name.to_owned()) {
                names.push(layer_name.to_owned());
            }

            // 2) Brush-reveal capsule shape layers are created by the
            //    compositor with the name `BrushReveal_{layer_id}` (note:
            //    the *id*, not the display name). They are alpha track
            //    mattes, so they must be 3D or the matte stays in 2D space
            //    while the camera moves, breaking the spotlight framing.
            let animation_type = layer
                .get("animation_type")
                .and_then(Value::as_str)
                .unwrap_or("none")
                .to_lowercase();
            let has_motion = animation_type != "none"
                && layer
                    .get("motion_keyframes")
                    .and_then(Value::as_array)
                    .map(|kfs| !kfs.is_empty())
                    .unwrap_or(false);
            if has_motion && !layer_id.is_empty() {
                let shape_name = format!("BrushReveal_{}", layer_id);
                if seen.insert(shape_name.clone()) {
                    names.push(shape_name);
                }
            }
        }

        names
    }
}
