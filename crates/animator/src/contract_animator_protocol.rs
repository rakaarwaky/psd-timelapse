//! Contract protocols for the Animator feature.
//!
//! One file per member: every protocol class the Animator boundary publishes
//! lives here. `IAnimatorProtocol` is the capability seam (AES402 moves every
//! per-stage verb off the single-entry-point `AnimatorAggregate::execute` onto
//! it); the remaining classes are the per-capability seams the orchestrator injects.

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::{FilePath, Rect2D};

use crate::taxonomy_animator_vo::{
    AnimatorManifestVO, BrushKeyframeVO, DragKeyframeVO, FrameRangeVO, MotionKeyframeVO,
    SourceDirectionVO,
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

    /// Persist one Animator manifest.
    ///
    /// Callers at L5/L6 transport boundaries must confine `output_path` via
    /// `psd_shared::utility_common_output_policy::resolve_for_write` before
    /// passing it here (review S10). Directory-style paths for not-yet-created
    /// directories must end with `/` or the platform separator (review N5).
    ///
    /// `run_timestamp` is `None` through every public entry point today
    /// (`AnimatorOrchestrator::write_manifest`/`orchestrate` and
    /// `AnimatorRequestVO` do not expose it); only the `None`/`manifest_timestamp()`
    /// default and future L3 callers are affected by this parameter.
    fn create_animator_manifest(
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
    /// Read the upstream Scripting manifest.
    fn read_manifest(
        &self,
        file_path: FilePath,
    ) -> Result<ScriptingManifest, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Generate deterministic Animator keyframes from one manifest.
    fn calculate_timeline(
        &self,
        manifest: &ScriptingManifest,
        progress_callback: Option<&ProgressCallback>,
    ) -> Result<AnimatorManifestVO, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Persist the Animator manifest for Compositor consumption.
    fn write_manifest(
        &self,
        animator_manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
    ) -> Result<FilePath, crate::taxonomy_animator_error::AnimatorDomainError>;

    /// Run read, calculate, and write in order.
    fn orchestrate(
        &self,
        manifest_path: FilePath,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        progress_callback: Option<&ProgressCallback>,
    ) -> Result<FilePath, crate::taxonomy_animator_error::AnimatorDomainError>;
}
