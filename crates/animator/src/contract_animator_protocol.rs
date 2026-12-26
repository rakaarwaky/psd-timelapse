//! Contract protocols for the Animator feature.
//!
//! One file per member: every protocol class the Animator boundary publishes
//! lives here. `IAnimatorProtocol` is the capability seam (AES402 moves every
//! per-stage verb off the single-entry-point `AnimatorAggregate::execute` onto
//! it); the remaining classes are the per-capability seams the orchestrator injects.

use std::collections::HashMap;

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::{FilePath, Rect2D};
use serde_json::Value;

use crate::taxonomy_animator_camera_vo::{CameraTimeline, CameraTransformKeyframe};
use crate::taxonomy_animator_canvas_vo::CameraFramingConfig;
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

/// Camera projection protocol — owns the end-to-end camera-manifest build:
/// framing geometry, per-frame camera state math, sparse keyframe sampling,
/// `CameraTimeline` derivation, and the authoritative 3D-layer whitelist.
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

    /// Build the entire camera-manifest payload end to end from a scripting
    /// manifest and the runner's per-layer keyframes.
    ///
    /// Owns every camera concern the previously-scattered runner helpers
    /// carried: scene bounds → framing config, sparse target-frame sampling
    /// of per-frame camera state, `CameraTimeline` derivation + phase
    /// population, and the 3D-layer whitelist. The runner (and everything
    /// above it) stays agnostic to how any of it is computed.
    ///
    /// # Arguments
    /// * `manifest` - the validated scripting manifest (canvas, layers,
    ///   total_frames, fps).
    /// * `layers_keyframes` - runner-generated per-layer keyframes, keyed by
    ///   layer id; their serialised form feeds the camera-tracking math.
    fn build_camera_manifest(
        &self,
        manifest: &ScriptingManifest,
        layers_keyframes: &HashMap<
            String,
            crate::taxonomy_animator_vo::AnimatorLayerManifestVO,
        >,
    ) -> Result<
        crate::taxonomy_animator_vo::CameraManifestBuildVO,
        crate::taxonomy_animator_error::AnimatorDomainError,
    >;
}
