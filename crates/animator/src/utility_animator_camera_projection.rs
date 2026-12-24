//! Stateless camera projection utilities for Animator.
//!
//! Pure functions that operate on manifest JSON values and framing config to
//! compute camera state per frame. No structs/traits/impls — only functions.
//! (AES404: utilities are stateless standalone functions, never duplicated
//! across capabilities.)

use std::collections::HashMap;

use psd_scripting::taxonomy_scripting_constant::{INTRO_DURATION, INTRO_ZOOM_DURATION};
use psd_shared::{Vector3, as_float};
use serde_json::Value;

use crate::taxonomy_animator_camera_vo::{CameraState, CameraTimeline};
use crate::taxonomy_animator_canvas_vo::CameraFramingConfig;
use crate::taxonomy_animator_constant::{
    CAMERA_FOLLOW_THROUGH_FRAMES, CAMERA_TRACK_ZOOM_FIT_MARGIN, CAMERA_ZOOM_MAX, CAMERA_ZOOM_MIN,
    OUTRO_CAMERA_DRIFT_MAX, OUTRO_CAMERA_LEAD_FRAMES, OUTRO_CAMERA_RESIDUAL_ZOOM,
    OUTRO_CAMERA_SETTLE_FRAMES, SENSOR_HEIGHT_MM,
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
    // Prefer the pixel-map bounds; fall back to the JSON `bounds` object so the
    // camera still resolves layer geometry (and thus zoom/pan) when the animator
    // runs without pixel data (its `LayerImageMap` is empty by design).
    let json_bounds: Option<(f32, f32, f32, f32)> = (|| {
        let b = manifest_layer.get("bounds")?;
        let get = |k: &str| -> Option<f32> { b.get(k).and_then(Value::as_f64).map(|v| v as f32) };
        let x = get("x")?;
        let y = get("y")?;
        let w = get("width")?;
        let h = get("height")?;
        Some((x, y, x + w, y + h))
    })();
    let bounds4: Option<(f32, f32, f32, f32)> = layer_images
        .get(&layer_id)
        .map(|(bounds, _)| {
            (
                bounds.0 as f32,
                bounds.1 as f32,
                bounds.2 as f32,
                bounds.3 as f32,
            )
        })
        .or(json_bounds);
    let Some((bl, bt, br, bb)) = bounds4 else {
        return (scene_size.0 as f32 / 2.0, scene_size.1 as f32 / 2.0, 1.0);
    };
    let mut center_x = (bl + br) / 2.0;
    let mut center_y = (bt + bb) / 2.0;
    let layer_w = br - bl;
    let layer_h = bb - bt;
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

/// Return normalized critically damped motion with no oscillation.
fn spring_progress(progress: f32) -> f32 {
    let clamped = progress.clamp(0.0, 1.0);
    let response = 6.0;
    let raw = 1.0 - (1.0 + response * clamped) * (-response * clamped).exp();
    let end = 1.0 - (1.0 + response) * (-response).exp();
    (raw / end).clamp(0.0, 1.0)
}

/// Compute blending weights between adjacent animated layers across transitions.
fn layer_transition_weights(
    timeline: &CameraTimeline,
    frame_index: usize,
    transition_frames: usize,
) -> HashMap<usize, f32> {
    let animated = &timeline.animated;
    if animated.is_empty() {
        return HashMap::new();
    }
    for i in 0..animated.len().saturating_sub(1) {
        let (curr_idx, _, current_end) = &animated[i];
        let next_idx = animated[i + 1].0;
        let next_start = animated[i + 1].1;
        let trans_end = next_start;
        let available_hold = next_start.saturating_sub(*current_end);
        let directed_frames = (transition_frames + 9).min(std::cmp::max(12, available_hold));
        let trans_start = next_start.saturating_sub(directed_frames);
        if trans_start <= frame_index && frame_index <= trans_end && trans_end > trans_start {
            let t = (frame_index - trans_start) as f32 / (trans_end - trans_start) as f32;
            let w_next = spring_progress(t);
            let w_curr = 1.0 - w_next;
            return HashMap::from([(*curr_idx, w_curr), (next_idx, w_next)]);
        }
    }
    for &(idx, start, end) in animated {
        if start <= frame_index && frame_index <= end {
            return HashMap::from([(idx, 1.0)]);
        }
    }
    for &(idx, start, _end) in animated.iter().rev() {
        if start <= frame_index {
            return HashMap::from([(idx, 1.0)]);
        }
    }
    HashMap::from([(animated[0].0, 1.0)])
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
    let scene_size = framing.scene_size;
    let scene_origin = framing.scene_origin;
    let scene_scale = framing.scene_scale;
    let camera_distance = framing.camera_distance;
    let target_center = framing.target_center;
    let output_size = framing.output_size;
    let focal_length = framing.focal_length;
    let timeline: CameraTimeline = timeline.map_or_else(
        || CameraTimeline::from_manifest_layers(manifest_layers),
        Clone::clone,
    );
    let animated = &timeline.animated;

    if let Some(&(_, first_start, _)) = animated.first()
        && frame_index < first_start
        && first_start > 0
    {
        let still_frames = first_start.min(
            ((first_start as f32 * INTRO_DURATION as f32)
                / (INTRO_DURATION as f32 + INTRO_ZOOM_DURATION as f32))
                .round() as usize,
        );
        let target_cam = compute_frame_camera_state(
            manifest_layers,
            layer_images,
            animator_layers,
            first_start,
            framing,
            ease,
            Some(&timeline),
        );
        let zoom_frames = std::cmp::max(1, first_start.saturating_sub(still_frames));
        let t = if frame_index < still_frames {
            0.0
        } else {
            (frame_index - still_frames) as f32 / zoom_frames as f32
        }
        .clamp(0.0, 1.0);
        let blend = spring_progress(t);
        let cur_x = target_cam.position.x * blend;
        let cur_y = target_cam.position.y * blend;
        let cur_z = camera_distance * (1.0 - blend) + target_cam.position.z * blend;
        return CameraState {
            position: Vector3::new(cur_x, cur_y, cur_z),
            target: Vector3::new(cur_x, cur_y, 0.0),
            ..CameraState::canonical()
        };
    }

    let tracking_frame = frame_index.saturating_sub(CAMERA_FOLLOW_THROUGH_FRAMES);
    let weights = layer_transition_weights(&timeline, tracking_frame, 15);
    if weights.is_empty() {
        return CameraState::canonical_with(camera_distance, focal_length, 10_000.0);
    }

    let final_end_frame = timeline.final_end_frame;
    let mut total_focus_x = 0.0;
    let mut total_focus_y = 0.0;
    let mut total_zoom = 0.0;
    for (idx, weight) in &weights {
        let (fx, fy, zoom) = camera_target_for_layer(
            &manifest_layers[*idx],
            layer_images,
            animator_layers,
            tracking_frame,
            scene_size,
            ease,
            final_end_frame,
        );
        total_focus_x += fx * weight;
        total_focus_y += fy * weight;
        total_zoom += zoom * weight;
    }

    let limited_zoom = total_zoom.clamp(CAMERA_ZOOM_MIN, CAMERA_ZOOM_MAX);

    // Cap the tracking zoom so the active layer's diagonal (with margin) still
    // fits the visible frame — otherwise the camera crops the tracked layer
    // (brush reveal / drag stroke) out of view. The compositor maps zoom to
    // focal_px = (focal_mm / sensor_mm) * output_h * zoom, and the camera sits
    // at cz = camera_distance / zoom in front of the z=0 scene plane, so
    // visible_width = output_w * camera_distance / (focal_px_at_zoom * zoom)
    // = output_w * camera_distance * sensor_mm / (focal_mm * output_h * zoom²).
    let focal_px_base = (focal_length / SENSOR_HEIGHT_MM) * output_size.1 as f32;
    let visible_w_base = output_size.0 as f32 * camera_distance / focal_px_base.max(1e-6);
    // Per-layer diagonal (scene units), weighted by the same transition weights.
    let mut total_diag = 0.0f32;
    for (idx, weight) in &weights {
        let b = manifest_layers[*idx]
            .get("bounds")
            .map(|b| {
                let w = b.get("width").and_then(Value::as_f64).unwrap_or(0.0) as f32;
                let h = b.get("height").and_then(Value::as_f64).unwrap_or(0.0) as f32;
                w.hypot(h)
            })
            .unwrap_or(0.0);
        total_diag += b * *weight;
    }
    let fit_zoom = if total_diag > 1.0 {
        let margin = CAMERA_TRACK_ZOOM_FIT_MARGIN;
        let z2 = (visible_w_base / (total_diag * margin)).max(1e-6);
        (z2.sqrt()).min(CAMERA_ZOOM_MAX)
    } else {
        f32::MAX
    };
    let limited_zoom = limited_zoom.min(fit_zoom).max(CAMERA_ZOOM_MIN);
    let cz = camera_distance / limited_zoom;
    let focal_px = (focal_length / SENSOR_HEIGHT_MM) * output_size.1 as f32;

    let dx = total_focus_x - scene_origin.0 as f32 - scene_size.0 as f32 / 2.0;
    // The layer's y axis points down in scene/PSD coordinates, but the
    // camera's y axis points up in world space. Inverting dy makes the
    // camera pan in the same direction as the brush/drag motion on screen:
    // a reveal sweeping downward moves the camera downward with it.
    let dy = total_focus_y - scene_origin.1 as f32 - scene_size.1 as f32 / 2.0;

    let anchor_y = (output_size.1 as f32 / 2.0 - target_center.1) / focal_px * camera_distance;
    let anchor_x = (target_center.0 - output_size.0 as f32 / 2.0) / focal_px * camera_distance;

    let layer_world_x = dx * scene_scale + anchor_x;
    let layer_world_y = dy * scene_scale + anchor_y;

    let target_cx = layer_world_x - (target_center.0 - output_size.0 as f32 / 2.0) * cz / focal_px;
    let target_cy = layer_world_y - (output_size.1 as f32 / 2.0 - target_center.1) * cz / focal_px;

    let mut outro_progress: Option<f32> = None;
    if let Some(final_end) = final_end_frame
        && let Some((_, final_range_end)) = timeline.final_layer_range
        && final_range_end >= final_end
    {
        let outro_start = final_end.saturating_sub(OUTRO_CAMERA_LEAD_FRAMES);
        if frame_index > outro_start {
            outro_progress = Some(
                ((frame_index - outro_start) as f32 / OUTRO_CAMERA_SETTLE_FRAMES as f32)
                    .clamp(0.0, 1.0),
            );
        }
    }
    let pan_scale = match outro_progress {
        Some(progress) => 1.0 - progress,
        None => ((limited_zoom - 1.0) / 0.5).clamp(0.0, 1.0),
    };
    let pan_x = target_cx * pan_scale;
    let pan_y = target_cy * pan_scale;

    CameraState {
        position: Vector3::new(pan_x, pan_y, cz),
        target: Vector3::new(pan_x, pan_y, 0.0),
        focal_length,
        ..CameraState::canonical()
    }
}

/// Intersect the camera ray through an output pixel with a world-Z plane.
#[must_use]
pub fn world_anchor_for_output_point(
    output_size: (u32, u32),
    output_point: (f32, f32),
    camera: &CameraState,
    plane_z: f32,
) -> Vector3 {
    let (width, height) = (output_size.0 as f32, output_size.1 as f32);
    let fx = camera.target.x - camera.position.x;
    let fy = camera.target.y - camera.position.y;
    let fz = camera.target.z - camera.position.z;
    let fl = (fx * fx + fy * fy + fz * fz).sqrt();
    if fl <= 0.0 {
        return Vector3::new(camera.position.x, camera.position.y, plane_z);
    }
    let forward = [fx / fl, fy / fl, fz / fl];

    let rx = forward[1] * camera.up.z - forward[2] * camera.up.y;
    let ry = forward[2] * camera.up.x - forward[0] * camera.up.z;
    let rz = forward[0] * camera.up.y - forward[1] * camera.up.x;
    let rl = (rx * rx + ry * ry + rz * rz).sqrt();
    if rl <= 0.0 {
        return Vector3::new(camera.position.x, camera.position.y, plane_z);
    }
    let right = [rx / rl, ry / rl, rz / rl];

    let up = [
        right[1] * forward[2] - right[2] * forward[1],
        right[2] * forward[0] - right[0] * forward[2],
        right[0] * forward[1] - right[1] * forward[0],
    ];

    let fov = 2.0 * (SENSOR_HEIGHT_MM / (2.0 * camera.focal_length)).atan();
    let aspect = width / height;
    let ndc_x = 2.0 * output_point.0 / width - 1.0;
    let ndc_y = 1.0 - 2.0 * output_point.1 / height;
    let hx = ndc_x * (fov / 2.0).tan() * aspect;
    let vy = ndc_y * (fov / 2.0).tan();

    let mut dx = forward[0] + right[0] * hx + up[0] * vy;
    let mut dy = forward[1] + right[1] * hx + up[1] * vy;
    let mut dz = forward[2] + right[2] * hx + up[2] * vy;
    let dl = (dx * dx + dy * dy + dz * dz).sqrt();
    if dl <= 0.0 || dz.abs() <= 1e-6 {
        return Vector3::new(camera.position.x, camera.position.y, plane_z);
    }
    dx /= dl;
    dy /= dl;
    dz /= dl;

    let distance = (plane_z - camera.position.z) / dz;
    if distance <= 0.0 {
        return Vector3::new(camera.position.x, camera.position.y, plane_z);
    }

    Vector3::new(
        camera.position.x + dx * distance,
        camera.position.y + dy * distance,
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
    let (width, height) = (output_size.0 as f32, output_size.1 as f32);
    let depth = camera.position.z - world.2;
    if depth <= 0.0 {
        return (width / 2.0, height / 2.0);
    }
    let pinhole = camera.focal_length * height / SENSOR_HEIGHT_MM;
    (
        width / 2.0 + (world.0 - camera.position.x) * pinhole / depth,
        height / 2.0 - (world.1 - camera.position.y) * pinhole / depth,
    )
}

/// Plane scale to cover full output frame under camera projection.
pub fn plane_scale_for_full_frame(
    output_size: (u32, u32),
    camera: &CameraState,
    plane_z: f32,
    plane_center: Option<Vector3>,
    margin: f32,
) -> Result<f32, String> {
    let (width, height) = output_size;
    if width == 0 || height == 0 {
        return Err("Output size must be positive".to_owned());
    }
    let plane_center = plane_center.unwrap_or(Vector3 {
        x: 0.0,
        y: 0.0,
        z: 0.0,
    });
    if margin < 1.0 {
        return Err("Full-frame plane margin must be at least one".to_owned());
    }
    let depth = camera.position.z - plane_z;
    if depth <= 0.0 {
        return Err("Plane must be in front of the camera".to_owned());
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
