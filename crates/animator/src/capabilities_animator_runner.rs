//! Animator capability implementing the `IAnimatorProtocol` seam.
//!
//! Owns the per-stage verb implementations (read, calculate, write, orchestrate)
//! that `AnimatorOrchestrator::execute` delegates to. Wires sibling capabilities
//! strictly through protocol trait objects (AES201 #8: no capability-to-capability
//! imports within the crate).

use std::collections::HashMap;
use std::sync::Arc;

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;

use crate::contract_animator_protocol::{
    IAnimateBrushProtocol, IAnimatorProtocol, IDragPathGeneratorProtocol, IManifestWriterProtocol,
    ProgressCallback,
};
use crate::taxonomy_animator_constant::{
    ANIMATION_TYPE_BRUSH, ANIMATION_TYPE_DRAG, ANIMATION_TYPE_NONE,
};
use crate::taxonomy_animator_error::{AnimatorDomainError, TrajectoryGenerationError};
use crate::taxonomy_animator_vo::{
    AnimatorLayerManifestVO, AnimatorManifestVO, BrushKeyframeVO, DragKeyframeVO, FrameNumber,
    FrameRangeVO, MotionKeyframeVO, SourceDirectionVO,
};
use crate::utility_animator_clip_warning::warn_clip_clamped;
use crate::utility_animator_motion_quality::motion_quality_issues;
use crate::utility_animator_timeline::compute_reveal_frame_range;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Per-stage Animator verbs: read, calculate, write, orchestrate.
pub struct AnimatorCapability {
    manifest_writer: Arc<dyn IManifestWriterProtocol>,
    drag_animator: Arc<dyn IDragPathGeneratorProtocol>,
    brush_animator: Arc<dyn IAnimateBrushProtocol>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IAnimatorProtocol for AnimatorCapability {
    fn read_manifest(&self, file_path: FilePath) -> Result<ScriptingManifest, AnimatorDomainError> {
        self.manifest_writer.read_scripting_manifest(file_path)
    }

    fn calculate_timeline(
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
            // Fail fast on unknown directions like Python's `__post_init__`
            // ValueError (review S1): never silently fall back to `center`.
            let source_direction =
                SourceDirectionVO::try_new(&layer.source_direction).map_err(|message| {
                    AnimatorDomainError::from(TrajectoryGenerationError::new(format!(
                        "Invalid source direction for layer {}: {message}",
                        layer.id
                    )))
                })?;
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
                    // Background fade is off: `none` layers keep their Photoshop
                    // opacity on every frame (no keyframes emitted).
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

        Ok(AnimatorManifestVO::new(
            manifest.total_frames,
            manifest.fps,
            manifest.duration_seconds,
            layers_keyframes,
        ))
    }

    fn write_manifest(
        &self,
        animator_manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
    ) -> Result<FilePath, AnimatorDomainError> {
        self.manifest_writer.create_animator_manifest(
            animator_manifest,
            output_path,
            psd_path,
            None,
        )
    }

    fn orchestrate(
        &self,
        manifest_path: FilePath,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        progress_callback: Option<&ProgressCallback>,
    ) -> Result<FilePath, AnimatorDomainError> {
        let scripting_manifest = self.read_manifest(manifest_path)?;
        let animator_manifest = self.calculate_timeline(&scripting_manifest, progress_callback)?;
        let resolved_psd_path: Option<FilePath> = psd_path
            .cloned()
            .or_else(|| scripting_manifest.psd_path.clone().map(FilePath::new));
        self.write_manifest(&animator_manifest, output_path, resolved_psd_path.as_ref())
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
}
