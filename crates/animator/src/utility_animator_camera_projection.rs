//! Stateless camera projection helpers for Animator.
//!
//! Pure functions that operate on manifest JSON values to compute a camera
//! target from native layer geometry and active motion. No structs/traits/impls
//! — only functions. (AES404: utilities are stateless standalone functions,
//! never duplicated across capabilities.)
//!
//! The end-to-end camera pipeline (`compute_frame_camera_state`, intro/outro
//! easing, layer transition blending) lives in
//! `capabilities_animator_camera_projection`; this module only provides the
//! low-level geometry helpers it composes.

use std::collections::HashMap;

use psd_shared::as_float;
use serde_json::Value;

use crate::taxonomy_animator_constant::{
    OUTRO_CAMERA_DRIFT_MAX, OUTRO_CAMERA_LEAD_FRAMES, OUTRO_CAMERA_RESIDUAL_ZOOM,
    OUTRO_CAMERA_SETTLE_FRAMES,
};
use crate::taxonomy_animator_vo::LayerImageMap;

/// Select the nearest Animator motion keyframe at a frame, clamped to range.
#[must_use]
pub fn manifest_motion_keyframe(animator_layer: &Value, frame_index: usize) -> Option<&Value> {
    let raw_keyframes = animator_layer
        .get("motion_keyframes")
        .and_then(Value::as_array)?;
    if raw_keyframes.is_empty() {
        return None;
    }
    let first_kf = &raw_keyframes[0];
    if frame_index < as_float(first_kf.get("frame"), 0.0) as usize {
        return Some(first_kf);
    }
    let last_kf = raw_keyframes.last()?;
    if frame_index > as_float(last_kf.get("frame"), 0.0) as usize {
        return Some(last_kf);
    }
    for kf in raw_keyframes.iter().rev() {
        if as_float(kf.get("frame"), 0.0) as usize <= frame_index {
            return Some(kf);
        }
    }
    raw_keyframes.first()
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
    let raw_name = manifest_layer
        .get("name")
        .and_then(Value::as_str)
        .unwrap_or("");
    let clean_name = raw_name.split('\0').next().unwrap_or_default();
    let layer_id = manifest_layer
        .get("id")
        .and_then(Value::as_str)
        .unwrap_or(clean_name)
        .to_owned();
    // Prefer pixel-map bounds when present; otherwise fall back to this
    // layer's own manifest geometry so the camera can track each animated
    // layer even when no pixel map is available.
    let bounds: (u32, u32, u32, u32) =
        layer_images
            .get(&layer_id)
            .map(|(b, _)| *b)
            .unwrap_or_else(|| {
                let b = manifest_layer
                    .get("bounds")
                    .cloned()
                    .unwrap_or_else(|| serde_json::json!({}));
                let x = b.get("x").and_then(|v| v.as_f64()).unwrap_or(0.0) as u32;
                let y = b.get("y").and_then(|v| v.as_f64()).unwrap_or(0.0) as u32;
                let w = b.get("width").and_then(|v| v.as_f64()).unwrap_or(0.0) as u32;
                let h = b.get("height").and_then(|v| v.as_f64()).unwrap_or(0.0) as u32;
                (x, y, x + w, y + h)
            });
    let mut center_x = (bounds.0 as f32 + bounds.2 as f32) / 2.0;
    let mut center_y = (bounds.1 as f32 + bounds.3 as f32) / 2.0;
    let layer_w = (bounds.2 - bounds.0) as f32;
    let layer_h = (bounds.3 - bounds.1) as f32;
    let anim_type = manifest_layer
        .get("animation_type")
        .and_then(Value::as_str)
        .unwrap_or("none")
        .to_lowercase();
    if anim_type == "none" {
        return (center_x, center_y, 1.0);
    }

    if anim_type == "brush" {
        let animator_layer = animator_layers
            .get(&layer_id)
            .cloned()
            .unwrap_or_else(|| Value::Object(Default::default()));
        if let Some(keyframe) = manifest_motion_keyframe(&animator_layer, frame_index) {
            center_x = as_float(keyframe.get("x"), center_x);
            center_y = as_float(keyframe.get("y"), center_y);
        }
    } else if anim_type == "drag" {
        let source_dir = manifest_layer
            .get("source_direction")
            .and_then(Value::as_str)
            .unwrap_or("center")
            .to_lowercase();
        let raw_vr = manifest_layer.get("visible_range");
        if let Some(vr) = raw_vr.and_then(Value::as_array)
            && vr.len() == 2
        {
            let v_start = as_float(vr.first(), 0.0) as usize;
            let v_end = as_float(vr.get(1), 0.0) as usize;
            let duration = std::cmp::max(1, v_end.saturating_sub(v_start));
            let prog = ((frame_index as f32 - v_start as f32) / duration as f32).clamp(0.0, 1.0);
            let offset_y = layer_h.max(1.0_f32);
            let offset_x = layer_w.max(1.0_f32);
            let mut start_focus_x = center_x;
            let mut start_focus_y = center_y;
            if source_dir.contains("bottom") {
                start_focus_y = center_y + offset_y;
            } else if source_dir.contains("top") {
                start_focus_y = center_y - offset_y;
            }
            if source_dir.contains("right") {
                start_focus_x = center_x + offset_x;
            } else if source_dir.contains("left") {
                start_focus_x = center_x - offset_x;
            }
            center_x = start_focus_x + (center_x - start_focus_x) * ease(prog);
            center_y = start_focus_y + (center_y - start_focus_y) * ease(prog);
        }
    }

    let diag = layer_w.hypot(layer_h);
    let scene_diag = (scene_size.0 as f32).hypot(scene_size.1 as f32);
    let rel_size = diag / scene_diag.max(1.0);

    let mut zoom = 2.5f32 + (0.5f32 - rel_size).clamp(0.0f32, 0.7f32);

    let raw_vr = manifest_layer.get("visible_range");
    if let (Some(final_end), Some(vr)) = (final_end_frame, raw_vr.and_then(Value::as_array))
        && vr.len() == 2
    {
        let end_frame = as_float(vr.get(1), 0.0) as usize;
        if end_frame >= final_end {
            let outro_start = end_frame.saturating_sub(OUTRO_CAMERA_LEAD_FRAMES);
            if frame_index > outro_start {
                let t = ((frame_index - outro_start) as f32 / OUTRO_CAMERA_SETTLE_FRAMES as f32)
                    .clamp(0.0, 1.0);
                let smooth = t * t * t * (t * (t * 6.0 - 15.0) + 10.0);
                let residual = (t * std::f32::consts::PI).sin().abs();
                zoom = zoom * (1.0 - smooth) + smooth + OUTRO_CAMERA_RESIDUAL_ZOOM * residual;
                let scene_center_x = scene_size.0 as f32 / 2.0;
                let scene_center_y = scene_size.1 as f32 / 2.0;
                let drift_x = ((scene_center_x - center_x) * 0.06)
                    .clamp(-OUTRO_CAMERA_DRIFT_MAX, OUTRO_CAMERA_DRIFT_MAX);
                let drift_y = ((scene_center_y - center_y) * 0.04)
                    .clamp(-OUTRO_CAMERA_DRIFT_MAX, OUTRO_CAMERA_DRIFT_MAX);
                let drift_x = if drift_x.abs() < 1.0 {
                    OUTRO_CAMERA_DRIFT_MAX * 0.35
                } else {
                    drift_x
                };
                let drift_y = if drift_y.abs() < 1.0 {
                    -OUTRO_CAMERA_DRIFT_MAX * 0.2
                } else {
                    drift_y
                };
                center_x += drift_x * residual;
                center_y += drift_y * residual;
            }
        }
    }

    (center_x, center_y, zoom)
}
