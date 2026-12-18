//! Stateless camera targeting, dynamic zoom, and 3D plane anchoring.
//!
//! Camera projection functions delegate to the canonical Animator implementation
//! (`psd_animator::utility_animator_camera_projection`) to avoid duplication
//! (AES305/AES404). Compositor-only scene helpers remain local.

use std::collections::HashMap;

use serde_json::Value;

use crate::taxonomy_compositor_scene_vo::{CameraState, SceneLayer, Vector3};
use crate::taxonomy_compositor_vo::{CameraFramingConfig, CameraTimeline};
use crate::taxonomy_design_mockup_vo::LayerImageMap;

/// Select the nearest Animator motion keyframe at a frame, clamped to range.
#[must_use]
pub fn manifest_motion_keyframe(animator_layer: &Value, frame_index: usize) -> Option<&Value> {
    psd_animator::utility_animator_camera_projection::manifest_motion_keyframe(
        animator_layer,
        frame_index,
    )
}

/// Compute a camera target from native layer geometry and active motion.
#[must_use]
pub fn camera_target_for_layer(
    manifest_layer: &Value,
    layer_images: &LayerImageMap,
    animator_layers: &HashMap<String, Value>,
    frame_index: usize,
    scene_size: (u32, u32),
    ease: fn(f32) -> f32,
    final_end_frame: Option<usize>,
) -> (f32, f32, f32) {
    psd_animator::utility_animator_camera_projection::camera_target_for_layer(
        manifest_layer,
        layer_images,
        animator_layers,
        frame_index,
        scene_size,
        ease,
        final_end_frame,
    )
}

/// Compute camera target and position for the active frame with smooth transitions.
#[must_use]
pub fn compute_frame_camera_state(
    manifest_layers: &[Value],
    layer_images: &LayerImageMap,
    animator_layers: &HashMap<String, Value>,
    frame_index: usize,
    framing: &CameraFramingConfig,
    ease: fn(f32) -> f32,
    timeline: Option<&CameraTimeline>,
) -> CameraState {
    psd_animator::utility_animator_camera_projection::compute_frame_camera_state(
        manifest_layers,
        layer_images,
        animator_layers,
        frame_index,
        framing,
        ease,
        timeline,
    )
}

/// Scale every scene layer transform around the camera center.
#[must_use]
pub fn scale_scene_layers(layers: &[SceneLayer], scale: f32) -> Vec<SceneLayer> {
    layers
        .iter()
        .map(|layer| {
            let mut layer = layer.clone();
            layer.transform.position.x *= scale;
            layer.transform.position.y *= scale;
            layer.transform.scale.x *= scale;
            layer.transform.scale.y *= scale;
            layer
        })
        .collect()
}

/// Anchor every scaled plane to its depth-specific camera anchor.
pub fn anchor_scene_layers(
    layers: &[SceneLayer],
    anchors_by_z: &HashMap<u32, Vector3>,
) -> Result<Vec<SceneLayer>, String> {
    let mut anchored = Vec::with_capacity(layers.len());
    for layer in layers {
        let anchor = anchors_by_z
            .get(&layer.transform.position.z.to_bits())
            .ok_or_else(|| {
                format!(
                    "Missing camera anchor for layer depth {}",
                    layer.transform.position.z
                )
            })?;
        let mut anchored_layer = layer.clone();
        anchored_layer.transform.position.x += anchor.x;
        anchored_layer.transform.position.y += anchor.y;
        anchored.push(anchored_layer);
    }
    Ok(anchored)
}

/// Intersect the camera ray through an output pixel with a world-Z plane.
#[must_use]
pub fn world_anchor_for_output_point(
    output_size: (u32, u32),
    output_point: (f32, f32),
    camera: &CameraState,
    plane_z: f32,
) -> Vector3 {
    psd_animator::utility_animator_camera_projection::world_anchor_for_output_point(
        output_size,
        output_point,
        camera,
        plane_z,
    )
}

/// Project one world point to output pixels for the frame's camera.
#[must_use]
pub fn world_to_output_point(
    output_size: (u32, u32),
    camera: &CameraState,
    world: (f32, f32, f32),
) -> (f32, f32) {
    psd_animator::utility_animator_camera_projection::world_to_output_point(
        output_size,
        camera,
        world,
    )
}

/// Re-export `Rect2D` for callers that need the shared VO shape.
pub use psd_shared::taxonomy_common_vo::Rect2D as _Rect2DReexport;
