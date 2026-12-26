//! Animator capability implementing the `IAnimatorProtocol` seam.
//!
//! The runner is deliberately agnostic to *how* the camera manifest is
//! produced: it generates the per-layer keyframes (brush/drag paths),
//! then hands the whole camera concern — scene → output framing, sparse
//! target-frame sampling, per-frame camera state math, `CameraTimeline`
//! derivation, and the authoritative 3D-layer whitelist — to the
//! injected `ICameraProjectionProtocol` (the `CapabilitiesCameraProjection`
//! capability). The runner itself only knows it receives an input
//! manifest + per-layer keyframes and receives back a camera build.
//!
//! Delegates every per-stage verb to the injected subsystem protocols
//! (AES201 #8: no capability-to-capability imports within the crate).
//! `IAnimatorProtocol` exposes only `orchestrate`; the orchestrator calls
//! the subsystem protocols directly for individual stage verbs.

use std::collections::HashMap;
use std::sync::Arc;

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;

use crate::contract_animator_protocol::{
    IAnimateBrushProtocol, IAnimatorProtocol, ICameraProjectionProtocol,
    IDragPathGeneratorProtocol, IManifestWriterProtocol, ProgressCallback,
};
use crate::taxonomy_animator_error::{AnimatorDomainError, TrajectoryGenerationError};
use crate::taxonomy_animator_vo::{
    AnimatorLayerManifestVO, AnimatorManifestVO, BrushKeyframeVO, DragKeyframeVO, FrameNumber,
    FrameRangeVO, MotionKeyframeVO, SourceDirectionVO,
};
use crate::utility_animator_clip_warning::warn_clip_clamped;
use crate::utility_animator_timeline::compute_reveal_frame_range;
use crate::utility_motion_quality::motion_quality_issues;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Per-stage Animator verbs delegated to subsystem protocols.
pub struct AnimatorCapability {
    manifest_writer: Arc<dyn IManifestWriterProtocol>,
    drag_animator: Arc<dyn IDragPathGeneratorProtocol>,
    brush_animator: Arc<dyn IAnimateBrushProtocol>,
    camera_projection: Arc<dyn ICameraProjectionProtocol>,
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
        // ── Per-layer keyframes (the runner's own concern) ─────────────────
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
                "brush" => {
                    (motion_keyframes, brush_keyframes) = self
                        .brush_animator
                        .generate_brush_path(bounds, reveal_frame_range)?;
                }
                "drag" => {
                    (motion_keyframes, drag_keyframes) = self.drag_animator.generate_drag_path(
                        source_direction.clone(),
                        bounds,
                        reveal_frame_range,
                    );
                }
                "none" => {
                    // Background fade is disabled; no-op for this animation type.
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

        // ── Camera concern: fully delegated to the projection capability ───
        // The runner does NOT know the framing math, the sparse sampling, the
        // per-frame camera state, the `CameraTimeline` phases, or which layers
        // must be 3D. It just hands the input (scripting manifest +
        // per-layer keyframes) to the camera capability and receives back the
        // opaque `CameraManifestBuildVO`.
        let camera_build = self
            .camera_projection
            .build_camera_manifest(manifest, &layers_keyframes)?;

        // ── Brush / drag manifest concerns: fully delegated to the path
        //    capabilities ─────────────────────────────────────────────────
        // The runner does NOT know which layers participate in
        // `brush-manifest.json` / `drag-manifest.json` nor the per-layer
        // entry shape. It just hands the per-layer keyframes to each path
        // capability and receives back the opaque build VO (`None` when
        // there is nothing to write — the manifest writer turns that into
        // its domain error, matching the pre-refactor behaviour).
        let brush_build = self.brush_animator.build_brush_manifest(&layers_keyframes);
        let drag_build = self.drag_animator.build_drag_manifest(&layers_keyframes);

        Ok(AnimatorManifestVO::new(
            manifest.total_frames,
            manifest.fps,
            manifest.duration_seconds,
            layers_keyframes,
        )
        .with_camera(Some(camera_build.framing))
        .with_camera_transform_keyframes(Some(camera_build.camera_transform_keyframes))
        .with_camera_timeline(Some(camera_build.camera_timeline))
        .with_camera_three_d_layers(camera_build.three_d_layers)
        .with_brush_manifest_build(brush_build)
        .with_drag_manifest_build(drag_build))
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
        // Sidecar manifests for camera, brush, and drag paths.
        let camera_path = self.manifest_writer.create_camera_manifest(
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
        Ok(camera_path)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl AnimatorCapability {
    /// Construct an `AnimatorCapability` from its four injected capability
    /// protocols (writer, drag, brush, camera-projection).
    #[must_use]
    pub fn new(
        manifest_writer: Arc<dyn IManifestWriterProtocol>,
        drag_animator: Arc<dyn IDragPathGeneratorProtocol>,
        brush_animator: Arc<dyn IAnimateBrushProtocol>,
        camera_projection: Arc<dyn ICameraProjectionProtocol>,
    ) -> Self {
        Self {
            manifest_writer,
            drag_animator,
            brush_animator,
            camera_projection,
        }
    }
}
