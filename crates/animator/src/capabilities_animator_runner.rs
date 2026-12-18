//! Animator capability implementing the `IAnimatorProtocol` seam.
//!
//! Delegates every per-stage verb to the three injected subsystem protocols
//! (AES201 #8: no capability-to-capability imports within the crate).
//! `IAnimatorProtocol` exposes only `orchestrate`; the orchestrator calls
//! the subsystem protocols directly for individual stage verbs.

use std::collections::HashMap;
use std::sync::Arc;

use image::RgbaImage;
use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;
use serde_json::Value;

use crate::contract_animator_protocol::{
    IAnimateBrushProtocol, IAnimatorProtocol, IDragPathGeneratorProtocol, IManifestWriterProtocol,
    ProgressCallback,
};
use crate::taxonomy_animator_camera_vo::{
    CameraKeyframe, CameraMotion, CameraTransformKeyframe,
};
use crate::taxonomy_animator_canvas_vo::{CameraFramingConfig};
use crate::taxonomy_animator_constant::{
    ANIMATION_TYPE_BRUSH, ANIMATION_TYPE_DRAG, ANIMATION_TYPE_NONE, BG_FADE_ENABLED,
    CANONICAL_ANIMATOR_HEIGHT, CANONICAL_ANIMATOR_WIDTH, CANVAS_CENTER_X, CANVAS_CENTER_Y,
    DEFAULT_CAMERA_DISTANCE, DEFAULT_FOCAL_LENGTH, SAFE_ZONE_FIT_FACTOR,
};
use crate::taxonomy_animator_error::{AnimatorDomainError, TrajectoryGenerationError};
use crate::taxonomy_animator_vo::{
    AnimatorLayerManifestVO, AnimatorManifestVO, BrushKeyframeVO, DragKeyframeVO, FrameNumber,
    FrameRangeVO, MotionKeyframeVO, SourceDirectionVO,
};
use crate::utility_animator_bg_fade::generate_bg_fade_keyframes;
use crate::utility_animator_camera_projection::compute_frame_camera_state as compute_camera_state;
use crate::utility_animator_clip_warning::warn_clip_clamped;
use crate::utility_animator_timeline::compute_reveal_frame_range;
use crate::utility_motion_quality::motion_quality_issues;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Per-stage Animator verbs delegated to subsystem protocols.
pub struct AnimatorCapability {
    manifest_writer: Arc<dyn IManifestWriterProtocol>,
    drag_animator: Arc<dyn IDragPathGeneratorProtocol>,
    brush_animator: Arc<dyn IAnimateBrushProtocol>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IAnimatorProtocol for AnimatorCapability {
    fn read_scripting_manifest(
        &self,
        file_path: FilePath,
    ) -> Result<ScriptingManifest, AnimatorDomainError> {
        self.manifest_writer.read_scripting_manifest(file_path)
    }

    fn calculate_timeline(
        &self,
        manifest: &ScriptingManifest,
        progress_callback: Option<&ProgressCallback>,
    ) -> Result<AnimatorManifestVO, AnimatorDomainError> {
        self.calculate_timeline_impl(manifest, progress_callback)
    }

    fn create_animator_manifest(
        &self,
        animator_manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, AnimatorDomainError> {
        self.manifest_writer.create_animator_manifest(
            animator_manifest,
            output_path,
            psd_path,
            run_timestamp,
        )
    }

    fn orchestrate(
        &self,
        manifest_path: FilePath,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        progress_callback: Option<&ProgressCallback>,
    ) -> Result<FilePath, AnimatorDomainError> {
        let scripting_manifest = self.read_scripting_manifest(manifest_path)?;
        let animator_manifest = self.calculate_timeline(&scripting_manifest, progress_callback)?;
        let resolved_psd_path: Option<FilePath> = psd_path
            .cloned()
            .or_else(|| scripting_manifest.psd_path.clone().map(FilePath::new));
        let animator_path = self.manifest_writer.create_animator_manifest(
            &animator_manifest,
            output_path,
            resolved_psd_path.as_ref(),
            None,
        )?;
        // Sidecar manifests for camera, brush, and drag paths.
        let _camera_path = self.manifest_writer.create_camera_manifest(
            &animator_manifest,
            output_path,
            resolved_psd_path.as_ref(),
            None,
        )?;
        let _ = self.manifest_writer.create_brush_manifest(
            &animator_manifest,
            output_path,
            resolved_psd_path.as_ref(),
            None,
        );
        let _ = self.manifest_writer.create_drag_manifest(
            &animator_manifest,
            output_path,
            resolved_psd_path.as_ref(),
            None,
        );
        Ok(animator_path)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl AnimatorCapability {
    /// Construct an `AnimatorCapability` from its three injected capability protocols.
    #[must_use]
    pub fn new(
        manifest_writer: Arc<dyn IManifestWriterProtocol>,
        drag_animator: Arc<dyn IDragPathGeneratorProtocol>,
        brush_animator: Arc<dyn IAnimateBrushProtocol>,
    ) -> Self {
        Self {
            manifest_writer,
            drag_animator,
            brush_animator,
        }
    }

    fn calculate_timeline_impl(
        &self,
        manifest: &ScriptingManifest,
        progress_callback: Option<&ProgressCallback>,
    ) -> Result<AnimatorManifestVO, AnimatorDomainError> {
        let mut layers_keyframes: HashMap<String, AnimatorLayerManifestVO> = HashMap::new();
        for (index, layer) in manifest.layers.iter().enumerate() {
            if let Some(cb) = progress_callback {
                cb((index + 1) as i64, manifest.layers.len() as i64, &layer.id);
            }
            let full_start = i64::try_from(layer.visible_range.0).unwrap_or(0);
            let full_end = i64::try_from(layer.visible_range.1).unwrap_or(0);
            let (reveal_start, reveal_end, clip_clamped) =
                compute_reveal_frame_range(full_start, full_end, layer.clip_duration, manifest.fps);
            if clip_clamped {
                warn_clip_clamped(full_start, full_end, layer.clip_duration, manifest.fps);
            }
            let full_frame_range =
                FrameRangeVO::new(FrameNumber::new(full_start), FrameNumber::new(full_end));
            let reveal_frame_range =
                FrameRangeVO::new(FrameNumber::new(reveal_start), FrameNumber::new(reveal_end));
            let source_direction = SourceDirectionVO::new(&layer.source_direction);
            let mut motion_keyframes: Vec<MotionKeyframeVO> = Vec::new();
            let mut brush_keyframes: Vec<BrushKeyframeVO> = Vec::new();
            let mut drag_keyframes: Vec<DragKeyframeVO> = Vec::new();

            let bounds = layer.bounds;

            match layer.animation_type.as_str() {
                ANIMATION_TYPE_BRUSH => {
                    (motion_keyframes, brush_keyframes) = self
                        .brush_animator
                        .generate_brush_path(bounds, reveal_frame_range)?;
                }
                ANIMATION_TYPE_DRAG => {
                    (motion_keyframes, drag_keyframes) = self.drag_animator.generate_drag_path(
                        source_direction.clone(),
                        bounds,
                        reveal_frame_range,
                    );
                }
                ANIMATION_TYPE_NONE => {
                    if BG_FADE_ENABLED {
                        motion_keyframes =
                            generate_bg_fade_keyframes(manifest, &layer.id, full_start, full_end);
                    }
                }
                _ => {
                    return Err(AnimatorDomainError::from(TrajectoryGenerationError::new(
                        format!(
                            "Unsupported animation type for layer {}: {}",
                            layer.id, layer.animation_type
                        ),
                    )));
                }
            }

            let quality_issues = motion_quality_issues(&motion_keyframes);
            if !quality_issues.is_empty() {
                return Err(AnimatorDomainError::from(TrajectoryGenerationError::new(
                    format!(
                        "Motion quality check failed for layer {}: {}",
                        layer.id,
                        quality_issues.join("; ")
                    ),
                )));
            }

            layers_keyframes.insert(
                layer.id.clone(),
                AnimatorLayerManifestVO {
                    layer_id: layer.id.clone(),
                    name: layer.name.clone(),
                    animation_type: layer.animation_type.clone(),
                    source_direction,
                    frame_range: full_frame_range,
                    bounds,
                    visible: layer.visible,
                    motion_keyframes,
                    brush_keyframes,
                    drag_keyframes,
                },
            );
        }

        // Build canvas mapping from the union of all layer bounds in the scripting
        // manifest. Scene size is the bounding box; scene origin is the minimum
        // coordinates; output is the canonical 1080×1920 9:16 frame.
        let (scene_size, scene_origin) = scene_bounds_from_layers(manifest);
        let output_size: (u32, u32) = (
            (CANONICAL_ANIMATOR_WIDTH.round() as u32).max(1),
            (CANONICAL_ANIMATOR_HEIGHT.round() as u32).max(1),
        );
        let doc_width = output_size.0.max(1) as f32;
        let doc_height = output_size.1.max(1) as f32;
        let scene_fit_scale = (doc_width / scene_size.0.max(1) as f32)
            .min(doc_height / scene_size.1.max(1) as f32)
            * SAFE_ZONE_FIT_FACTOR;

        let framing = CameraFramingConfig {
            scene_size,
            scene_origin,
            scene_scale: scene_fit_scale,
            camera_distance: DEFAULT_CAMERA_DISTANCE,
            target_center: (CANVAS_CENTER_X, CANVAS_CENTER_Y),
            output_size,
            focal_length: DEFAULT_FOCAL_LENGTH,
        };

        // Build per-frame camera keyframes by sampling `compute_frame_camera_state`
        // at every frame of the timeline. The layer image map is empty here
        // (animator does not hold pixel data); the projection utility falls back
        // to the layer bounds centre when no pixel map is available.
        let manifest_layers_json = manifest_to_json_layers(manifest);
        let empty_images: HashMap<String, ((u32, u32, u32, u32), Arc<RgbaImage>)> = HashMap::new();
        let mut animator_layers_json: HashMap<String, Value> = HashMap::new();
        for (id, layer_vo) in &layers_keyframes {
            let value = serde_json::to_value(layer_vo)
                .unwrap_or_else(|_| Value::Object(Default::default()));
            animator_layers_json.insert(id.clone(), value);
        }

        let mut camera_transform_keyframes: Vec<CameraTransformKeyframe> =
            Vec::with_capacity(
                manifest
                    .total_frames
                    .saturating_sub(1)
                    .try_into()
                    .unwrap_or(usize::MAX),
            );
        let mut camera_keyframes: Vec<CameraKeyframe> = Vec::with_capacity(
            manifest
                .total_frames
                .saturating_sub(1)
                .try_into()
                .unwrap_or(usize::MAX),
        );
        for frame_index in 0..manifest.total_frames {
            let camera_state = compute_camera_state(
                &manifest_layers_json,
                &empty_images,
                &animator_layers_json,
                frame_index as usize,
                &framing,
                ease_f32,
                None,
            );
            let keyframe =
                keyframe_from_camera_state(frame_index as usize, &camera_state, &framing);
            camera_keyframes.push(keyframe);
            camera_transform_keyframes.push(transform_keyframe_from_camera_state(
                frame_index as usize,
                &camera_state,
                &framing,
            ));
        }

        let camera_motion = CameraMotion::new(camera_keyframes.clone()).ok();

        Ok(AnimatorManifestVO::new(
            manifest.total_frames,
            manifest.fps,
            manifest.duration_seconds,
            layers_keyframes,
        )
        .with_camera(
            Some(camera_keyframes),
            camera_motion,
            Some(framing),
        )
        .with_camera_transform_keyframes(Some(camera_transform_keyframes)))
    }

}

/// Adapt the animator's `f64` silk-ease curve to the camera framing `f32` math.
fn ease_f32(progress: f32) -> f32 {
    crate::utility_animator_silk_easing::silk_ease(f64::from(progress)) as f32
}

/// Compute scene size and origin as the bounding box of all layer `bounds`
/// fields in the scripting manifest. Returns `(1, 1), (0, 0)` when the
/// manifest has no layers so the canvas mapping remains well-defined.
#[must_use]
fn scene_bounds_from_layers(manifest: &ScriptingManifest) -> ((u32, u32), (u32, u32)) {
    if manifest.layers.is_empty() {
        return ((1, 1), (0, 0));
    }
    let mut min_x = f64::MAX;
    let mut min_y = f64::MAX;
    let mut max_x = f64::MIN;
    let mut max_y = f64::MIN;
    for layer in &manifest.layers {
        let b = layer.bounds;
        min_x = min_x.min(b.x);
        min_y = min_y.min(b.y);
        max_x = max_x.max(b.x + b.width);
        max_y = max_y.max(b.y + b.height);
    }
    let scene_width = (max_x - min_x).max(1.0).round() as u32;
    let scene_height = (max_y - min_y).max(1.0).round() as u32;
    let scene_size = (scene_width, scene_height);
    let scene_origin = (min_x.round() as u32, min_y.round() as u32);
    (scene_size, scene_origin)
}

/// Convert scripting manifest layers to the `Value` array shape consumed by
/// `compute_frame_camera_state` (reads `animation_type`, `visible_range`, `bounds`,
/// `source_direction`, and `name` keys).
fn manifest_to_json_layers(manifest: &ScriptingManifest) -> Vec<Value> {
    manifest
        .layers
        .iter()
        .map(|layer| {
            serde_json::json!({
                "id": layer.id,
                "name": layer.name,
                "animation_type": layer.animation_type,
                "source_direction": layer.source_direction,
                "visible_range": [layer.visible_range.0, layer.visible_range.1],
                "bounds": {
                    "x": layer.bounds.x,
                    "y": layer.bounds.y,
                    "width": layer.bounds.width,
                    "height": layer.bounds.height
                }
            })
        })
        .collect()
}

/// Convert a sampled `CameraState` into a single `CameraKeyframe` using the
/// canonical 2-D pan/zoom parameters. Pitch and yaw are left at 0° (the
/// animator's camera stays axis-aligned; tilt is a compositor rendering concern).
#[must_use]
fn keyframe_from_camera_state(
    frame_index: usize,
    camera_state: &crate::taxonomy_animator_camera_vo::CameraState,
    framing: &CameraFramingConfig,
) -> CameraKeyframe {
    let zoom = framing.camera_distance / camera_state.position.z.max(1e-6);
    let clamped_zoom = zoom.clamp(1e-6, f32::MAX);
    CameraKeyframe::new(
        frame_index,
        camera_state.target.x,
        camera_state.target.y,
        0.0,
        0.0,
        clamped_zoom,
    )
    .unwrap_or_else(|_| CameraKeyframe {
        frame_index,
        pan_x: camera_state.target.x,
        pan_y: camera_state.target.y,
        tilt_x_degrees: 0.0,
        tilt_y_degrees: 0.0,
        zoom: 1.0,
    })
}

/// Convert a sampled `CameraState` into a `CameraTransformKeyframe` carrying
/// world-space position, look-at target, and pan/tilt/zoom transform.
#[must_use]
fn transform_keyframe_from_camera_state(
    frame_index: usize,
    camera_state: &crate::taxonomy_animator_camera_vo::CameraState,
    framing: &CameraFramingConfig,
) -> CameraTransformKeyframe {
    let zoom = framing.camera_distance / camera_state.position.z.max(1e-6);
    CameraTransformKeyframe {
        frame_index,
        position: camera_state.position,
        target: camera_state.target,
        up: camera_state.up,
        pan_x: camera_state.target.x,
        pan_y: camera_state.target.y,
        tilt_x_degrees: 0.0,
        tilt_y_degrees: 0.0,
        zoom: zoom.clamp(1e-6, f32::MAX),
    }
}