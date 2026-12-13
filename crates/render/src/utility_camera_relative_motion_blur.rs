//! Adaptive camera-relative temporal supersampling in linear light.
//!
//! Mirrors `modules/renderer/src/utility_camera_relative_motion_blur.py`.
//! Imports `taxonomy_*` only (AES201 #5).

use std::collections::HashMap;

use psd_compositor::taxonomy_compositor_scene_vo::{
    CameraState, Rotation3, Scale3, SceneFrame, SceneLayer, SceneTransform, Vector3,
};

use crate::taxonomy_renderer_constant::{
    MOTION_BLUR_HIGH_VELOCITY_PX, MOTION_BLUR_KEYFRAME_BOUNDARY_RATIO, MOTION_BLUR_LOW_VELOCITY_PX,
};
use crate::taxonomy_renderer_error::RendererError;
use crate::taxonomy_renderer_fbo_accum_vo::accumulate_rgba_linear_light;
use crate::taxonomy_renderer_vo::{look_at_mat4, mat4_mul, perspective_mat4};

const fn mix(start: f32, end: f32, progress: f32) -> f32 {
    start + (end - start) * progress
}

const fn mix_vec3(start: Vector3, end: Vector3, progress: f32) -> Vector3 {
    Vector3::new(
        mix(start.x, end.x, progress),
        mix(start.y, end.y, progress),
        mix(start.z, end.z, progress),
    )
}

const fn mix_transform(
    start: SceneTransform,
    end: SceneTransform,
    progress: f32,
) -> SceneTransform {
    SceneTransform {
        position: mix_vec3(start.position, end.position, progress),
        rotation: Rotation3::new(
            mix(start.rotation.x, end.rotation.x, progress),
            mix(start.rotation.y, end.rotation.y, progress),
            mix(start.rotation.z, end.rotation.z, progress),
        ),
        scale: Scale3::new(
            mix(start.scale.x, end.scale.x, progress),
            mix(start.scale.y, end.scale.y, progress),
            mix(start.scale.z, end.scale.z, progress),
        ),
    }
}

const fn mix_camera(start: &CameraState, end: &CameraState, progress: f32) -> CameraState {
    CameraState {
        position: mix_vec3(start.position, end.position, progress),
        target: mix_vec3(start.target, end.target, progress),
        up: mix_vec3(start.up, end.up, progress),
        focal_length: mix(start.focal_length, end.focal_length, progress),
        near_clip: end.near_clip,
        far_clip: end.far_clip,
    }
}

/// Build one interpolated geometry/camera subframe inside a shutter interval.
#[must_use]
pub fn interpolate_scene_frame(start: &SceneFrame, end: &SceneFrame, progress: f32) -> SceneFrame {
    let clamped = progress.clamp(0.0, 1.0);
    let start_layers: HashMap<&str, &SceneLayer> = start
        .layers
        .iter()
        .map(|l| (l.layer_id.as_str(), l))
        .collect();

    let mut layers = Vec::with_capacity(end.layers.len());
    for end_layer in &end.layers {
        let Some(start_layer) = start_layers.get(end_layer.layer_id.as_str()).copied() else {
            layers.push(end_layer.clone());
            continue;
        };
        let moved = start_layer.transform.position != end_layer.transform.position;
        let opacity = if moved {
            mix(start_layer.opacity, end_layer.opacity, clamped)
        } else {
            end_layer.opacity
        };
        let mut interpolated = end_layer.clone();
        interpolated.transform = mix_transform(start_layer.transform, end_layer.transform, clamped);
        interpolated.opacity = opacity;
        layers.push(interpolated);
    }

    SceneFrame {
        layers,
        camera: mix_camera(&start.camera, &end.camera, clamped),
        output_size: end.output_size,
        frame_index: end.frame_index,
    }
}

fn has_temporal_discontinuity(start: &SceneFrame, end: &SceneFrame) -> bool {
    if start.layers.len() != end.layers.len() {
        return true;
    }
    let start_map: HashMap<&str, bool> = start
        .layers
        .iter()
        .map(|l| (l.layer_id.as_str(), l.visible))
        .collect();
    end.layers
        .iter()
        .any(|l| start_map.get(l.layer_id.as_str()).copied() != Some(l.visible))
}

fn project_layer_center(frame: &SceneFrame, layer: &SceneLayer) -> Option<(f32, f32)> {
    let out_size = (frame.output_size.0 as usize, frame.output_size.1 as usize);
    let pv = mat4_mul(
        &perspective_mat4(&frame.camera, out_size),
        &look_at_mat4(&frame.camera),
    );
    let p = layer.transform.position;
    let clip_x = pv[0][0] * p.x + pv[0][1] * p.y + pv[0][2] * p.z + pv[0][3];
    let clip_y = pv[1][0] * p.x + pv[1][1] * p.y + pv[1][2] * p.z + pv[1][3];
    let clip_w = pv[3][0] * p.x + pv[3][1] * p.y + pv[3][2] * p.z + pv[3][3];
    if clip_w.abs() <= 1e-6 {
        return None;
    }
    let ndc_x = clip_x / clip_w;
    let ndc_y = clip_y / clip_w;
    let (w, h) = frame.output_size;
    Some((
        (ndc_x + 1.0) * w as f32 * 0.5,
        (1.0 - ndc_y) * h as f32 * 0.5,
    ))
}

fn relative_screen_velocity(start: &SceneFrame, end: &SceneFrame) -> f32 {
    let start_map: HashMap<&str, &SceneLayer> = start
        .layers
        .iter()
        .filter(|l| l.visible)
        .map(|l| (l.layer_id.as_str(), l))
        .collect();

    let mut maximum = 0.0f32;
    for end_layer in &end.layers {
        if !end_layer.visible {
            continue;
        }
        let Some(start_layer) = start_map.get(end_layer.layer_id.as_str()).copied() else {
            continue;
        };
        if let (Some(first), Some(last)) = (
            project_layer_center(start, start_layer),
            project_layer_center(end, end_layer),
        ) {
            let dist = (last.0 - first.0).hypot(last.1 - first.1);
            if dist > maximum {
                maximum = dist;
            }
        }
    }
    maximum
}

fn has_keyframe_boundary(
    previous: &SceneFrame,
    current: &SceneFrame,
    following: &SceneFrame,
) -> bool {
    let prev_vel = relative_screen_velocity(previous, current);
    let next_vel = relative_screen_velocity(current, following);
    let (slower, faster) = if prev_vel <= next_vel {
        (prev_vel, next_vel)
    } else {
        (next_vel, prev_vel)
    };
    if slower <= MOTION_BLUR_LOW_VELOCITY_PX {
        return faster >= MOTION_BLUR_LOW_VELOCITY_PX;
    }
    faster / slower >= MOTION_BLUR_KEYFRAME_BOUNDARY_RATIO
}

/// Choose 1 or 3 centered shutter samples from relative screen velocity.
#[must_use]
pub fn centered_shutter_samples(
    previous: Option<&SceneFrame>,
    current: &SceneFrame,
    following: Option<&SceneFrame>,
) -> (Vec<SceneFrame>, Vec<f32>) {
    let (Some(prev), Some(next)) = (previous, following) else {
        return (vec![current.clone()], vec![1.0]);
    };
    if prev.output_size != current.output_size
        || next.output_size != current.output_size
        || has_temporal_discontinuity(prev, current)
        || has_temporal_discontinuity(current, next)
        || has_keyframe_boundary(prev, current, next)
    {
        return (vec![current.clone()], vec![1.0]);
    }

    let velocity =
        relative_screen_velocity(prev, current).max(relative_screen_velocity(current, next));
    if velocity < MOTION_BLUR_LOW_VELOCITY_PX {
        return (vec![current.clone()], vec![1.0]);
    }
    let weights = if velocity < MOTION_BLUR_HIGH_VELOCITY_PX {
        vec![0.20, 0.60, 0.20]
    } else {
        vec![0.15, 0.70, 0.15]
    };
    let samples = vec![
        interpolate_scene_frame(prev, current, 0.85),
        current.clone(),
        interpolate_scene_frame(current, next, 0.15),
    ];
    (samples, weights)
}

/// Return `(start, end, progress)` triples matching `n_samples` shutter samples.
///
/// # Errors
///
/// Returns `RendererError::Validation` when `n_samples` is unsupported or neighbors are missing.
pub fn shutter_sample_pairs<'a>(
    previous: Option<&'a SceneFrame>,
    current: &'a SceneFrame,
    following: Option<&'a SceneFrame>,
    n_samples: usize,
) -> Result<Vec<(&'a SceneFrame, &'a SceneFrame, f32)>, RendererError> {
    match n_samples {
        1 => Ok(vec![(current, current, 1.0)]),
        3 => {
            let (Some(prev), Some(next)) = (previous, following) else {
                return Err(RendererError::Validation(
                    "3-sample shutter requires previous and following frames".to_owned(),
                ));
            };
            Ok(vec![
                (prev, current, 0.85),
                (current, current, 1.0),
                (current, next, 0.15),
            ])
        }
        5 => {
            let (Some(prev), Some(next)) = (previous, following) else {
                return Err(RendererError::Validation(
                    "5-sample shutter requires previous and following frames".to_owned(),
                ));
            };
            Ok(vec![
                (prev, current, 0.80),
                (prev, current, 0.90),
                (current, current, 1.0),
                (current, next, 0.10),
                (current, next, 0.20),
            ])
        }
        _ => Err(RendererError::Validation(format!(
            "shutter_sample_pairs: unsupported sample count {n_samples}"
        ))),
    }
}

/// Combine raster samples with a weighted shutter curve in linear light.
///
/// # Errors
///
/// Returns `RendererError::Rasterization` on invalid dimensions or sample lengths.
pub fn accumulate_linear_light(
    samples: &[&[u8]],
    weights: &[f32],
    width: usize,
    height: usize,
) -> Result<Vec<u8>, RendererError> {
    accumulate_rgba_linear_light(samples, weights, width, height)
}
