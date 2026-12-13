//! Contract protocols for the Compositor feature.
//!
//! One file per member: every protocol class the Compositor boundary publishes
//! lives here. `ICompositorProtocol` is the capability seam (AES402 moves every
//! per-stage verb off the single-entry-point `CompositorAggregate::execute` onto
//! it, so the concrete orchestrator keeps its dispatch arm delegating to one
//! interface instead of one method per verb); the remaining classes are the
//! per-capability seams the orchestrator injects.
//!
//! §5 step 4 additions:
//! - `IRasterizerProtocol` lives **here** (compositor contract), not in
//!   `render` or `shared` — `render` implements it over the GPU path while the
//!   CPU implementation ships in `capabilities_software_rasterizer.rs`.
//! - `ISurfaceDigestProtocol` is the digest-cache seam: the runner's
//!   per-frame `invalidate_digest_cache()` call site (in Python it imported the
//!   renderer's taxonomy function directly) dispatches through this protocol,
//!   implemented by `render` and injected by the composition root, so
//!   `compositor` imports only its own contract.

use std::collections::HashMap;
use std::path::PathBuf;

use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineStage, PsdToMp4Config};
use serde_json::Value;

use crate::taxonomy_compositor_constant::DEFAULT_BACKGROUND;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_preparation_vo::{
    CompositorManifestsVO, CompositorRunPathsVO, CompositorTimingVO, SceneLayoutVO,
};
use crate::taxonomy_compositor_scene_vo::{
    CameraState, SceneFrame, SceneLayer, SurfaceImageResolver, Vector3,
};
use crate::taxonomy_compositor_vo::{
    CameraFramingConfig, CameraMotion, CameraTimeline, CanvasMapping, CanvasRect,
    CompositedSceneVO, InteractionFrameContext, InteractionSpriteVO, ScreenSpaceTransform,
};
use crate::taxonomy_design_mockup_vo::{DesignMockupFrameRequest, LayerImageMap, SceneSpaceVO};

/// Pre-constructed VO objects the planning capability hands to subsystem calls.
///
/// The orchestrator consumes these pre-converted VOs so it never calls
/// `str()` on a `Path` or constructs `FilePath` / manifest path VOs itself
/// (AES405).
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ManifestPlannerVO {
    /// Absolute PSD path.
    pub psd_path: PathBuf,
    /// Scripting manifest destination.
    pub scripting_manifest_path: PathBuf,
    /// Animator manifest destination.
    pub animator_manifest_path: PathBuf,
}

/// Camera projection protocol for compositor.
pub trait ICameraProjectionProtocol: Send + Sync {
    /// Return a perspective camera state sampled from pan/tilt/zoom keyframes.
    fn camera_state_from_motion(
        &self,
        frame_index: usize,
        motion: &CameraMotion,
        output_size: (u32, u32),
    ) -> Result<CameraState, CompositorDomainError>;

    /// Return the world point at a layer depth under an output pixel anchor.
    fn world_anchor_for_output_point(
        &self,
        output_size: (u32, u32),
        output_point: (f32, f32),
        camera: &CameraState,
        plane_z: f32,
    ) -> Vector3;

    /// Return the scale needed for an output-sized plane to cover the viewport.
    fn plane_scale_for_full_frame(
        &self,
        output_size: (u32, u32),
        camera: &CameraState,
        plane_z: f32,
        plane_center: Option<Vector3>,
        margin: f32,
    ) -> Result<f32, CompositorDomainError>;

    /// Compute the dynamic tracking camera state for a frame.
    ///
    /// `timeline` is the scene-scoped animated-layer timeline built once per
    /// scene and reused across frame samples; omitting it builds the timeline
    /// for the single call (one-shot/debug callers).
    fn compute_frame_camera_state(
        &self,
        manifest_layers: &[Value],
        layer_images: &LayerImageMap,
        animator_layers: &HashMap<String, Value>,
        frame_index: usize,
        framing: &CameraFramingConfig,
        timeline: Option<&CameraTimeline>,
    ) -> Result<CameraState, CompositorDomainError>;
}

/// Canvas mapping protocol.
pub trait ICanvasMappingProtocol: Send + Sync {
    /// Create the shared 9:16 mapping for one compositor run.
    fn build_canvas_mapping(
        &self,
        output_size: (u32, u32),
        scene_size: (u32, u32),
        scene_origin: (u32, u32),
        document_rect: Option<CanvasRect>,
    ) -> CanvasMapping;
}

/// Build the plane stack that one frame of a composited scene carries.
pub trait ICompositorFrameCompositionProtocol: Send + Sync {
    /// Compose the ordered plane stack for one frame descriptor.
    ///
    /// # Errors
    ///
    /// Returns `Err` when a scene field needed to place a plane is unusable.
    fn build_scene_frame(
        &self,
        scene: &CompositedSceneVO,
        frame_index: usize,
    ) -> Result<SceneFrame, CompositorDomainError>;
}

/// Per-stage verbs the Compositor aggregate dispatches onto.
pub trait ICompositorProtocol: Send + Sync {
    /// Return whether one video pipeline is currently executing.
    fn active(&self) -> bool;

    /// Return the active pipeline stage.
    fn stage(&self) -> PipelineStage;

    /// Register a progress callback for pipeline stage events.
    fn set_progress_callback(&self, callback: crate::taxonomy_compositor_vo::ProgressCallback);

    /// Request cancellation at the next safe sequential boundary.
    fn cancel(&self);

    /// Plan manifests and resolve the run-static scene description.
    ///
    /// # Errors
    ///
    /// Returns `Err` when another video already holds the run reservation, the
    /// PSD source is missing/unsupported, or preparation fails.
    fn prepare_scene(
        &self,
        psd_path: &std::path::Path,
        work_dir: &std::path::Path,
        background: Option<&str>,
    ) -> Result<CompositedSceneVO, CompositorDomainError>;

    /// Yield immutable frame descriptors on demand in monotonic order.
    ///
    /// Returns the frame descriptors in a `Vec` snapshot (iteration is
    /// deterministic: frames in `0..total_frames` order). Raises
    /// `RunReservationError` (mapped to [`CompositorDomainError`]) when another
    /// video holds the reservation.
    fn iter_frames(
        &self,
        scene: &CompositedSceneVO,
    ) -> Result<Vec<SceneFrame>, CompositorDomainError>;
}

/// Reserve the run work layout and validate the manifests it generates.
pub trait ICompositorRunPlanningProtocol: Send + Sync {
    /// Create the run's work folders and return every path it writes.
    ///
    /// # Errors
    ///
    /// Returns `Err` when the work directory cannot be created.
    fn reserve_run_paths(
        &self,
        source_path: &std::path::Path,
        work_dir: &std::path::Path,
    ) -> Result<CompositorRunPathsVO, CompositorDomainError>;

    /// Return pre-constructed VO objects for the subsystem manifest calls.
    ///
    /// Converts `Path` values into taxonomy VOs inside this capability so the
    /// orchestrator never calls `to_string_lossy` on a `Path` or constructs VO
    /// objects itself (AES405).
    fn manifest_planner_vo(&self, paths: &CompositorRunPathsVO) -> ManifestPlannerVO;

    /// Read both manifests and reject incompatible layer structures.
    ///
    /// # Errors
    ///
    /// Returns `Err` when a planned manifest was never written, is not valid
    /// JSON, has incompatible layer structures, or declares no frame count/FPS.
    fn read_generated_manifests(
        &self,
        paths: &CompositorRunPathsVO,
    ) -> Result<CompositorManifestsVO, CompositorDomainError>;

    /// Copy both generated manifests into this run's archive folder.
    fn archive_generated_manifests(
        &self,
        paths: &CompositorRunPathsVO,
    ) -> Result<(), CompositorDomainError>;

    /// Accept only a positive declared frame count and frame rate.
    ///
    /// # Errors
    ///
    /// Returns `Err` when the declared timeline is not positive.
    fn validate_frame_timing(
        &self,
        manifests: &CompositorManifestsVO,
    ) -> Result<CompositorTimingVO, CompositorDomainError>;
}

/// Resolve the run-static layout and assemble the scene it composites.
pub trait ICompositorSceneAssemblyProtocol: Send + Sync {
    /// Resolve scene geometry, mappings, planes, and safe-zone transform.
    ///
    /// # Errors
    ///
    /// Returns `Err` when the extracted layers cannot produce a usable scene
    /// space (empty extraction or an empty document rect).
    fn resolve_layout(
        &self,
        paths: &CompositorRunPathsVO,
        manifests: &CompositorManifestsVO,
        config: &PsdToMp4Config,
    ) -> Result<SceneLayoutVO, CompositorDomainError>;

    /// Persist the static planes and build the immutable scene value object.
    ///
    /// # Errors
    ///
    /// Returns `Err` when a static plane texture cannot be written or the
    /// assembled scene timeline/output size is invalid.
    fn assemble_scene(
        &self,
        paths: &CompositorRunPathsVO,
        manifests: &CompositorManifestsVO,
        timing: &CompositorTimingVO,
        layout: &SceneLayoutVO,
        config: &PsdToMp4Config,
    ) -> Result<CompositedSceneVO, CompositorDomainError>;
}

/// Design mockup protocol: extract planes and fit the safe-zone silhouette.
pub trait IDesignMockupProtocol: Send + Sync {
    /// Derive scene size and origin from extracted layer bounds.
    fn infer_scene_space(&self, layer_images: &LayerImageMap) -> SceneSpaceVO;

    /// Create base scene layers from extracted mockup planes.
    fn map_layers(
        &self,
        layer_images: &LayerImageMap,
        manifest_layers: &[Value],
        canvas_size: (u32, u32),
        texture_dir: &std::path::Path,
        scene_origin: (u32, u32),
    ) -> Vec<SceneLayer>;

    /// Fit the extracted mockup alpha silhouette inside the Photoshop safe area.
    fn adaptive_safe_zone_transform(
        &self,
        output_size: (u32, u32),
        document_rect: (u32, u32, u32, u32),
        layer_images: &LayerImageMap,
        manifest_layers: &[Value],
        document_safe_rect: (f32, f32, f32, f32),
        document_viewport: (f32, f32, f32, f32),
    ) -> ScreenSpaceTransform;

    /// Build ordered, scaled, anchored, independent design mockup planes for one frame.
    fn generate_design_mockup(
        &self,
        request: &DesignMockupFrameRequest,
    ) -> Result<Vec<SceneLayer>, CompositorDomainError>;

    /// Extract root layers and bounding boxes from a PSD document.
    fn load_psd_root_layers(
        &self,
        psd_path: &std::path::Path,
    ) -> Result<LayerImageMap, CompositorDomainError>;

    /// Render the Photoshop chrome frame (window bars and panels).
    ///
    /// The Python capability builds the chrome as vector-placed planes: toolbar,
    /// layers panel, options bar, and top menu. Returns the chrome planes for
    /// the frame. When the `photoshop_ui` capability is wired, the scene
    /// assembly delegates here; otherwise the default no-op returns empty.
    fn render_photoshop_chrome(&self, request: &DesignMockupFrameRequest) -> Vec<SceneLayer>;
}

/// Interaction UI protocol: resolve the cursor/brush sprites for one frame.
pub trait IInteractionUIProtocol: Send + Sync {
    /// Resolve the cursor/brush sprites and their projected positions.
    fn generate_interaction_ui(
        &self,
        context: &InteractionFrameContext,
        frame_index: usize,
    ) -> Result<InteractionSpriteVO, CompositorDomainError>;
}

/// Contract for rasterizing one `SceneFrame` into an RGBA image (§5 step 2).
///
/// Lives in `compositor` (not `render`, not `shared`): the renderer implements
/// this over the GPU path, and the CPU implementation ships here in
/// `capabilities_software_rasterizer.rs` so `debug` reaches it through the
/// compositor aggregate without a `render` dependency.
pub trait IRasterizerProtocol: Send + Sync {
    /// Draw every visible plane of `scene_frame` onto a transparent canvas.
    ///
    /// # Errors
    ///
    /// Implementations return `Err` only for internal failures (e.g. an image
    /// encode); a non-`SceneFrame` input is prevented by the typed signature.
    fn rasterize(&self, scene_frame: &SceneFrame) -> Result<image::RgbaImage, String>;

    /// Rasterize with an optional surface-image resolver (shared pixel cache).
    ///
    /// The Python `render_scene_software` accepts an optional surface manager;
    /// this default forwards to [`Self::rasterize`] for implementations that do
    /// not use a cache.
    fn rasterize_with_resolver(
        &self,
        scene_frame: &SceneFrame,
        _surface_manager: Option<&dyn SurfaceImageResolver>,
    ) -> Result<image::RgbaImage, String> {
        self.rasterize(scene_frame)
    }
}

/// Digest-cache seam (§5 step 4).
///
/// The Python runner called `invalidate_digest_cache()` (a renderer taxonomy
/// function that drops every memoised pixel digest at a frame boundary)
/// directly. `compositor` now dispatches through this protocol instead; the
/// implementation lives in `render` (which owns the memo) and is injected by
/// the composition root. The default no-op implementation suits the CPU-only
/// wiring where no GPU surface manager memo exists.
pub trait ISurfaceDigestProtocol: Send + Sync {
    /// Drop every memoised pixel digest at a frame boundary.
    fn invalidate_digest_cache(&self);
}

/// Default [`ISurfaceDigestProtocol`] — owns no surface memo, so invalidation
/// is a no-op (the CPU rasterizer's resolver computes fresh digests).
#[derive(Debug, Default)]
pub struct NoopSurfaceDigestProtocol;

impl ISurfaceDigestProtocol for NoopSurfaceDigestProtocol {
    fn invalidate_digest_cache(&self) {
        tracing::trace!("noop surface digest cache invalidation");
    }
}

/// Default background name when a config omits one.
#[must_use]
pub fn default_background() -> &'static str {
    DEFAULT_BACKGROUND
}

/// Re-export the shared config VO for capability constructors.
pub use psd_shared::taxonomy_pipeline_state_vo::PsdToMp4Config as CompositorConfigVO;

/// File-path VO alias used by manifest planner plumbing.
pub type PlannerFilePath = FilePath;

#[cfg(test)]
mod tests {
    use super::*;

    struct CountingDigest {
        calls: std::sync::atomic::AtomicUsize,
    }

    impl ISurfaceDigestProtocol for CountingDigest {
        fn invalidate_digest_cache(&self) {
            self.calls.fetch_add(1, std::sync::atomic::Ordering::SeqCst);
        }
    }

    #[test]
    fn surface_digest_protocol_is_dispatchable() {
        let digest = CountingDigest {
            calls: std::sync::atomic::AtomicUsize::new(0),
        };
        let seam: &dyn ISurfaceDigestProtocol = &digest;
        seam.invalidate_digest_cache();
        seam.invalidate_digest_cache();
        assert_eq!(digest.calls.load(std::sync::atomic::Ordering::SeqCst), 2);
    }

    #[test]
    fn noop_surface_digest_is_constructible() {
        let noop = NoopSurfaceDigestProtocol;
        noop.invalidate_digest_cache();
    }
}
