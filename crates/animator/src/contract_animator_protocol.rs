//! Contract protocols for the Animator feature.
//!
//! One file per member: every protocol class the Animator boundary publishes
//! lives here. `IAnimatorProtocol` is the capability seam (AES402 moves every
//! per-stage verb off the single-entry-point `AnimatorAggregate::execute` onto
//! it); the remaining classes are the per-capability seams the orchestrator injects.

use std::collections::HashMap;

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::{FilePath, Rect2D};

use crate::taxonomy_animator_camera_vo::{CameraTimeline, CameraTransformKeyframe};
use crate::taxonomy_animator_canvas_vo::CameraFramingConfig;
use crate::taxonomy_animator_vo::{
    AnimatorBuildResult, AnimatorLayerManifestVO, AnimatorManifestVO, BrushKeyframeVO,
    BrushManifestBuildVO, CameraManifestBuildVO, DragKeyframeVO, DragManifestBuildVO, FrameRangeVO,
    LayerImageMap, MotionKeyframeVO, SourceDirectionVO,
};

/// Generate brush reveal progress and motion data for one layer, and own the
/// end-to-end brush-manifest build (per-layer entry collection + payload
/// shaping for `brush-manifest.json`).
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

    /// Build the entire brush-manifest payload end to end from the runner's
    /// per-layer keyframes.
    ///
    /// Owns every brush-manifest concern the previously-scattered writer
    /// helpers carried: which layers participate in `brush-manifest.json`,
    /// and the per-layer entry shape (`layer_id`, `name`, `animation_type`,
    /// motion keyframes). Returns `None` when no layer carries motion
    /// keyframes (nothing to write) — the writer turns that into its
    /// domain error. The runner stays agnostic to how the payload is shaped.
    ///
    /// # Arguments
    /// * `layers_keyframes` - runner-generated per-layer keyframes, keyed by
    ///   layer id; the entries are built from the layers that carry motion
    ///   keyframes.
    fn build_brush_manifest(
        &self,
        layers_keyframes: &HashMap<String, AnimatorLayerManifestVO>,
    ) -> Option<BrushManifestBuildVO>;
}

/// Generate motion and drag keyframes for one animated layer, and own the
/// end-to-end drag-manifest build (per-layer entry collection + payload
/// shaping for `drag-manifest.json`).
pub trait IDragPathGeneratorProtocol: Send + Sync {
    /// Move from the selected source edge to the PSD-native target bounds.
    fn generate_drag_path(
        &self,
        source_direction: SourceDirectionVO,
        target_bounds: Rect2D,
        frame_range: FrameRangeVO,
    ) -> (Vec<MotionKeyframeVO>, Vec<DragKeyframeVO>);

    /// Build the entire drag-manifest payload end to end from the runner's
    /// per-layer keyframes.
    ///
    /// Owns every drag-manifest concern the previously-scattered writer
    /// helpers carried: which layers participate in `drag-manifest.json`,
    /// and the per-layer entry shape (`layer_id`, `name`, `animation_type`,
    /// `source_direction`, drag keyframes). Returns `None` when no layer
    /// carries drag keyframes (nothing to write) — the writer turns that
    /// into its domain error. The runner stays agnostic to how the payload
    /// is shaped.
    ///
    /// # Arguments
    /// * `layers_keyframes` - runner-generated per-layer keyframes, keyed by
    ///   layer id; the entries are built from the layers that carry drag
    ///   keyframes.
    fn build_drag_manifest(
        &self,
        layers_keyframes: &HashMap<String, AnimatorLayerManifestVO>,
    ) -> Option<DragManifestBuildVO>;
}

/// Protocol for Animator manifest persistence.
pub trait IManifestWriterProtocol: Send + Sync {
    /// Read one validated Scripting manifest.
    fn read_scripting_manifest(
        &self,
        file_path: FilePath,
    ) -> Result<ScriptingManifest, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Persist the standalone camera manifest (`camera-manifest.json`) from the
    /// camera build payload (framing, transform keyframes, timeline, 3D layers).
    ///
    /// Returns the written path. Real serialization/IO failures are errors.
    fn create_camera_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        camera: &CameraManifestBuildVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<FilePath, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Persist the standalone brush manifest (`brush-manifest.json`) carrying
    /// only per-layer transformation path data (frame, x, y, opacity) for
    /// EffectCraft brush reveal application.
    ///
    /// Returns `Ok(Some(path))` with the written path, or `Ok(None)` when the
    /// brush build is absent (no brush layers — nothing to write). Real
    /// failures (serialization, directory creation, file write) are errors.
    fn create_brush_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        brush: Option<&BrushManifestBuildVO>,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<Option<FilePath>, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Persist the standalone drag manifest (`drag-manifest.json`) carrying
    /// only per-layer transformation path data (frame, x, y) for EffectCraft
    /// drag application.
    ///
    /// Returns `Ok(Some(path))` with the written path, or `Ok(None)` when the
    /// drag build is absent (no drag layers — nothing to write). Real failures
    /// (serialization, directory creation, file write) are errors.
    fn create_drag_manifest(
        &self,
        manifest: &AnimatorManifestVO,
        drag: Option<&DragManifestBuildVO>,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        run_timestamp: Option<&str>,
    ) -> Result<Option<FilePath>, crate::taxonomy_animator_error::AnimatorDomainError>;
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
    ///
    /// Returns the typed [`AnimatorBuildResult`] carrying the serialisable
    /// manifest plus the camera/brush/drag build payloads.
    fn calculate_timeline(
        &self,
        manifest: &ScriptingManifest,
        progress_callback: Option<&ProgressCallback>,
    ) -> Result<AnimatorBuildResult, crate::taxonomy_animator_error::AnimatorDomainError>;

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
    /// * `timeline` - Optional scene-scoped timeline built from the complete manifest.
    ///   When omitted, the final animated layer's visible end starts the outro,
    ///   which settles over the default frame span. Manifest duration, fps and
    ///   any subsequent hold are unavailable, so this may differ from a full build.
    ///
    /// Returns the sampled `CameraTransformKeyframe` for the frame.
    fn compute_frame_camera_transform(
        &self,
        manifest_layers: &[psd_scripting::LayerManifest],
        layer_images: &LayerImageMap,
        animator_layers: &HashMap<String, crate::taxonomy_animator_vo::AnimatorLayerManifestVO>,
        frame_index: usize,
        framing: &CameraFramingConfig,
        timeline: Option<&CameraTimeline>,
    ) -> Result<CameraTransformKeyframe, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Build the entire camera-manifest payload end to end from a scripting
    /// manifest and the runner's per-layer keyframes.
    ///
    /// Owns every camera concern the previously-scattered runner helpers
    /// carried: PSD canvas → framing config, sparse target-frame sampling
    /// of per-frame camera state, `CameraTimeline` derivation + phase
    /// population, and the 3D-layer whitelist. The runner (and everything
    /// above it) stays agnostic to how any of it is computed.
    ///
    /// # Arguments
    /// * `manifest` - the validated scripting manifest (canvas, layers,
    ///   total_frames, fps).
    /// * `layers_keyframes` - runner-generated per-layer keyframes, keyed by
    ///   layer id; their typed keyframes feed the camera-tracking math.
    fn build_camera_manifest(
        &self,
        manifest: &ScriptingManifest,
        layers_keyframes: &HashMap<String, crate::taxonomy_animator_vo::AnimatorLayerManifestVO>,
    ) -> Result<
        crate::taxonomy_animator_vo::CameraManifestBuildVO,
        crate::taxonomy_animator_error::AnimatorDomainError,
    >;
}
