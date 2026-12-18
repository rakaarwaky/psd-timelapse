//! Contract protocols for the Animator feature.
//!
//! One file per member: every protocol class the Animator boundary publishes
//! lives here. `IAnimatorProtocol` is the capability seam (AES402 moves every
//! per-stage verb off the single-entry-point `AnimatorAggregate::execute` onto
//! it); the remaining classes are the per-capability seams the orchestrator injects.

use std::collections::HashMap;

use psd_scripting::ScriptingManifest;
use psd_shared::Vector3;
use psd_shared::taxonomy_common_vo::{FilePath, Rect2D};
use serde_json::Value;

use crate::taxonomy_animator_camera_vo::{
    CameraMotion, CameraState, CameraTimeline, CameraTransformKeyframe,
};
use crate::taxonomy_animator_canvas_vo::{CameraFramingConfig};
use crate::taxonomy_animator_vo::{
    AnimatorManifestVO, BrushKeyframeVO, DragKeyframeVO, FrameRangeVO, LayerImageMap,
    MotionKeyframeVO, SourceDirectionVO,
};

/// Generate brush reveal progress and motion data for one layer.
pub trait IAnimateBrushProtocol: Send + Sync {
    /// Sweep along the layer's longest axis with monotonic pressure.
    ///
    /// Returns `BrushPathError` when the sweep path cannot be resolved
    /// (non-finite or zero-dimension bounds), matching the Python
    /// `BrushPathAnimator.generate_brush_path` contract (FR-ANIMATOR-002).
    fn generate_brush_path(
        &self,
        layer_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> Result<
        (Vec<MotionKeyframeVO>, Vec<BrushKeyframeVO>),
        crate::taxonomy_animator_error::AnimatorDomainError,
    >;
}

/// Generate motion and drag keyframes for one animated layer.
pub trait IDragPathGeneratorProtocol: Send + Sync {
    /// Move from the selected source edge to the PSD-native target bounds.
    fn generate_drag_path(
        &self,
        source_direction: SourceDirectionVO,
        target_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> (Vec<MotionKeyframeVO>, Vec<DragKeyframeVO>);
}

/// Protocol for Animator manifest persistence.
pub trait IManifestWriterProtocol: Send + Sync {
    /// Read one validated Scripting manifest.
    fn read_scripting_manifest(
        &self,
        file_path: FilePath,
    ) -> Result<ScriptingManifest, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Persist the standalone camera manifest (`camera-manifest.json`) from the
    /// Animator manifest's camera transform keyframes (position, rotation, scale).
    ///
    /// Returns the written path. Errors when the manifest carries no camera
    /// transform keyframes.
    fn create_camera_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Persist the standalone brush manifest (`brush-manifest.json`) carrying
    /// only per-layer transformation path data (frame, x, y, opacity) for
    /// EffectCraft brush reveal application.
    ///
    /// Returns the written path. Errors when no brush keyframes exist.
    fn create_brush_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Persist the standalone drag manifest (`drag-manifest.json`) carrying
    /// only per-layer transformation path data (frame, x, y) for EffectCraft
    /// drag application.
    ///
    /// Returns the written path. Errors when no drag keyframes exist.
    fn create_drag_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, crate::taxonomy_animator_error::AnimatorDomainError>;
}

/// Per-stage verbs the Animator aggregate dispatches onto.
/// `ProgressCallback` reports `(done, total, layer_id)` to the caller.
pub use crate::taxonomy_animator_vo::ProgressCallback;

pub trait IAnimatorProtocol: Send + Sync {
    /// Read one typed, bounds-bearing Scripting manifest.
    fn read_scripting_manifest(
        &self,
        file_path: FilePath,
    ) -> Result<ScriptingManifest, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Generate geometry-aware keyframes while preserving layer metadata.
    fn calculate_timeline(
        &self,
        manifest: &ScriptingManifest,
        progress_callback: Option<&ProgressCallback>,
    ) -> Result<
        crate::taxonomy_animator_vo::AnimatorManifestVO,
        crate::taxonomy_animator_error::AnimatorDomainError,
    >;

    /// Run read, calculate, and write in order.
    fn orchestrate(
        &self,
        manifest_path: FilePath,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        progress_callback: Option<&ProgressCallback>,
    ) -> Result<FilePath, crate::taxonomy_animator_error::AnimatorDomainError>;
}

/// Protocol for persisting an already-computed Animator manifest into sidecar
/// files (camera, brush, and drag). This is the write-side counterpart to
/// `IManifestWriterProtocol::read_scripting_manifest`, and covers the
/// `AnimatorOperationVO::WriteManifest` verb.
pub trait IManifestWriterWriteProtocol: Send + Sync {
    /// Persist the standalone camera manifest (`camera-manifest.json`) from the
    /// Animator manifest's camera transform keyframes (position, rotation, scale).
    ///
    /// Returns the written path. Errors when the manifest carries no camera
    /// transform keyframes.
    fn create_camera_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Persist the standalone brush manifest (`brush-manifest.json`).
    fn create_brush_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Persist the standalone drag manifest (`drag-manifest.json`).
    fn create_drag_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, crate::taxonomy_animator_error::AnimatorDomainError>;
}

/// Camera projection protocol — deterministic camera state computation and
/// world-space anchoring for EffectCraft camera application.
pub trait ICameraProjectionProtocol: Send + Sync {
    /// Compute dynamic tracking camera transform for a frame from the full manifest.
    ///
    /// # Arguments
    /// * `manifest_layers` - Scripting manifest layers with bounds and animation metadata.
    /// * `layer_images` - Extracted layer pixel maps keyed by manifest id.
    /// * `animator_layers` - Animator-generated keyframes keyed by layer id.
    /// * `frame_index` - Zero-based frame index to compute.
    /// * `framing` - Camera framing configuration for the scene.
    /// * `timeline` - Pre-built scene-scoped camera timeline (optional; builds inline if omitted).
    ///
    /// Returns the sampled `CameraTransformKeyframe` for the frame.
    fn compute_frame_camera_transform(
        &self,
        manifest_layers: &[Value],
        layer_images: &LayerImageMap,
        animator_layers: &HashMap<String, Value>,
        frame_index: usize,
        framing: &CameraFramingConfig,
        timeline: Option<&CameraTimeline>,
    ) -> Result<CameraTransformKeyframe, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Sample camera transform from a pre-computed `CameraMotion` sequence.
    ///
    /// # Arguments
    /// * `frame_index` - Zero-based frame index.
    /// * `motion` - Validated camera keyframe sequence.
    /// * `output_size` - Target output `(width, height)`.
    ///
    /// Returns a `CameraTransformKeyframe` interpolated from the motion keyframes.
    fn camera_transform_from_motion(
        &self,
        frame_index: usize,
        motion: &CameraMotion,
        output_size: (u32, u32),
    ) -> Result<CameraTransformKeyframe, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Compute the world-space point at a layer depth under an output pixel anchor.
    ///
    /// # Arguments
    /// * `output_size` - Target output `(width, height)`.
    /// * `output_point` - Pixel coordinates `(x, y)` in output space.
    /// * `camera` - Current camera state.
    /// * `plane_z` - Layer plane Z depth in world units.
    ///
    /// Returns the world-space `Vector3` at the plane depth.
    fn world_anchor_for_output_point(
        &self,
        output_size: (u32, u32),
        output_point: (f32, f32),
        camera: &CameraState,
        plane_z: f32,
    ) -> Vector3;

    /// Compute the scale needed for an output-sized plane to cover the viewport.
    ///
    /// # Arguments
    /// * `output_size` - Target output `(width, height)`.
    /// * `camera` - Current camera state.
    /// * `plane_z` - Layer plane Z depth in world units.
    /// * `plane_center` - Optional plane center offset; defaults to origin.
    /// * `margin` - Safety margin multiplier (≥1.0).
    ///
    /// Returns the required plane scale factor.
    fn plane_scale_for_full_frame(
        &self,
        output_size: (u32, u32),
        camera: &CameraState,
        plane_z: f32,
        plane_center: Option<Vector3>,
        margin: f32,
    ) -> Result<f32, crate::taxonomy_animator_error::AnimatorDomainError>;
}
