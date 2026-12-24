//! Contract protocols for the Compositor feature.
//!
//! One file per member: every protocol class the Compositor boundary publishes
//! lives here. `ICompositorProtocol` is the capability seam (AES402 moves every
//! per-stage verb off the single-entry-point `CompositorAggregate::execute` onto
//! it, so the concrete orchestrator keeps its dispatch arm delegating to one
//! interface instead of one method per verb); the remaining classes are the
//! per-capability seams the orchestrator injects.
//!
//! §5 EffectCraft: the five EffectCraft capability seams live here. Each
//! implementation shells out to `effectcraft-cli` (v0.26.0), loading and
//! persisting the same `.ecproj` on every call because every CLI exec runs as
//! a fresh process.

use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_vo::{LayerId, SessionPreparationParams};
use psd_shared::{EffectcraftTransportConfig, taxonomy_pipeline_state_vo::PipelineStage};

use crate::taxonomy_compositor_scene_vo::SceneFrame;
use crate::taxonomy_compositor_vo::CompositedSceneVO;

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
        effectcraft_transport: Option<EffectcraftTransportConfig>,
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

    /// Build one immutable frame descriptor on demand for lazy streaming.
    ///
    /// # Errors
    ///
    /// Returns `Err` when cancelled or frame composition fails.
    fn build_frame(
        &self,
        scene: &CompositedSceneVO,
        frame_index: usize,
    ) -> Result<SceneFrame, CompositorDomainError>;
}

// ─── EffectCraft capability protocols (Phase 2) ───────────────────────────────
//
// The EffectCraft execution contract lives in the compositor crate: the
// orchestrator dispatches per-stage verbs to these seams, and the compositor
// implementation shells out to `effectcraft-cli` (v0.26.0). Each call loads
// and persists the same `.ecproj` because every `effectcraft-cli exec` runs as
// a fresh process.

/// EffectCraft composition setup: create `.ecproj` and a vertical comp.
pub trait ICompositorEffectcraftSetupProtocol: Send + Sync {
    /// Create a new EffectCraft project and a 1080×1920 composition.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the CLI invocation fails or the
    /// manifest values are invalid.
    fn create_effectcraft_comp(
        &self,
        ecproj_path: &std::path::Path,
        fps: u32,
        duration_sec: f64,
        psd_path: &std::path::Path,
    ) -> Result<(), CompositorDomainError>;

    /// Persist the active EffectCraft composition to disk.
    ///
    /// Invokes `file.save` on `effectcraft-cli`, writing the current
    /// in-memory project state back to `ecproj_path` so that the
    /// composition is fully saved before the runner hands off to the
    /// renderer.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the CLI invocation fails.
    fn save_project(&self, ecproj_path: &std::path::Path) -> Result<(), CompositorDomainError>;
}

/// EffectCraft media importer: import PSD layers and reusable overlay assets.
pub trait ICompositorEffectcraftImporterProtocol: Send + Sync {
    /// Import a media file into the active composition and return its item id.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the import fails.
    fn import_media(
        &self,
        ecproj_path: &std::path::Path,
        media_path: &std::path::Path,
        import_as: &str,
        add_to_comp: bool,
    ) -> Result<u32, CompositorDomainError>;

    /// Import shared overlay assets (brush.png, cursor.png) by name.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when any import fails.
    fn import_shared_assets(
        &self,
        ecproj_path: &std::path::Path,
        assets_dir: &std::path::Path,
    ) -> Result<std::collections::HashMap<String, u32>, CompositorDomainError>;

    /// Import PSD layers plus shared overlay assets in one call.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when any import fails.
    fn import_psd_with_shared_assets(
        &self,
        ecproj_path: &std::path::Path,
        psd_path: &std::path::Path,
        assets_dir: &std::path::Path,
    ) -> Result<std::collections::HashMap<String, u32>, CompositorDomainError>;

    /// Import a PSD as individual layer-sized items, add them to the active
    /// composition, and return a mapping from layer name to EffectCraft item id.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the import or layer inspection fails.
    fn import_psd_layers(
        &self,
        ecproj_path: &std::path::Path,
        psd_path: &std::path::Path,
    ) -> Result<std::collections::HashMap<String, u32>, CompositorDomainError>;

    /// Read the imported PSD composition's width/height (the size EffectCraft
    /// created when the PSD was imported as `compositionLayerSizes`).
    ///
    /// The importer places footage layers into the 1080×1920 main comp using
    /// `compute_psd_fit_transform(imported_w, imported_h, 1080, 1920)` — that
    /// same fit is what every other placed element (brush stroke, drag path,
    /// mask-reveal capsule) must use to land in the same comp space.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when `effectcraft-cli info` cannot be
    /// run or the project carries no non-main composition.
    fn imported_comp_size(
        &self,
        ecproj_path: &std::path::Path,
    ) -> Result<(f64, f64), CompositorDomainError>;
}

/// EffectCraft timeline: set layer in/out points.
pub trait ICompositorEffectcraftTimelineProtocol: Send + Sync {
    /// Apply layer timeline (in/out points) for one layer.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the CLI invocation fails.
    fn apply_timeline(
        &self,
        ecproj_path: &std::path::Path,
        layer: crate::taxonomy_compositor_vo::LayerTarget<'_>,
        start_sec: f64,
        end_sec: f64,
        total_duration: f64,
    ) -> Result<(), CompositorDomainError>;
}

/// EffectCraft drag keyframe: apply drag-manifest.json keyframes to layers.
pub trait ICompositorEffectcraftDragKeyframeProtocol: Send + Sync {
    /// Apply all drag keyframes from drag-manifest.json.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the manifest is invalid or
    /// a CLI invocation fails.
    fn apply_drag_keyframes(
        &self,
        ecproj_path: &std::path::Path,
        importer: &dyn ICompositorEffectcraftImporterProtocol,
        layer_mapping: &std::collections::HashMap<String, u32>,
        manifest_path: &std::path::Path,
        fps: f64,
        fit_transform: (f64, f64, f64),
    ) -> Result<std::collections::HashMap<String, u32>, CompositorDomainError>;
}

/// EffectCraft brush keyframe: apply brush-manifest.json keyframes to the
/// brush overlay layer.
pub trait ICompositorEffectcraftBrushKeyframeProtocol: Send + Sync {
    /// Apply brush keyframes from brush-manifest.json to the brush overlay layer.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the manifest is invalid or a
    /// CLI invocation fails.
    fn apply_brush_keyframes(
        &self,
        ecproj_path: &std::path::Path,
        importer: &dyn ICompositorEffectcraftImporterProtocol,
        manifest_path: &std::path::Path,
        fps: f64,
        fit_transform: (f64, f64, f64),
        cross_axes: &std::collections::HashMap<String, f64>,
    ) -> Result<u32, CompositorDomainError>;
}

/// EffectCraft camera: create a 3D camera and apply camera keyframes.
pub trait ICompositorEffectcraftCameraProtocol: Send + Sync {
    /// Create a 3D camera in the active composition and return its layer id.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the CLI invocation fails.
    fn add_camera(&self, ecproj_path: &std::path::Path) -> Result<LayerId, CompositorDomainError>;

    /// Apply one camera keyframe (position/orientation/zoom).
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the CLI invocation fails.
    fn apply_camera_keyframe(
        &self,
        ecproj_path: &std::path::Path,
        layer: crate::taxonomy_compositor_vo::LayerTarget<'_>,
        prop_path: &str,
        time_sec: f64,
        value: [f64; 3],
    ) -> Result<(), CompositorDomainError>;

    /// Apply every keyframe entry in `camera-manifest.json` to a camera layer.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the manifest is invalid or a CLI
    /// invocation fails.
    fn apply_camera_keyframes_from_manifest(
        &self,
        ecproj_path: &std::path::Path,
        camera_layer_id: LayerId,
        manifest_path: &std::path::Path,
        fps: f64,
    ) -> Result<usize, CompositorDomainError>;
}

/// Persistent EffectCraft session seam.
///
/// Signature types are taxonomy-only (`EffectcraftTransportConfig` VO,
/// `CompositorDomainError`, `serde_json::Value`, `std::path::Path`) —
/// no capabilities imports, keeping AES201 row 6 clean.
pub trait ICompositorEffectcraftSessionProtocol: Send {
    /// Connect a session, resolving the transport from `config`.
    ///
    /// For `McpStdio`, spawns the persistent `effectcraft-cli mcp` child.
    /// For `Fake`, activates the in-memory test transport.
    fn connect(&mut self, config: EffectcraftTransportConfig) -> Result<(), CompositorDomainError>;

    /// Execute one engine command and return its result value.
    fn exec(
        &mut self,
        command: &str,
        params: serde_json::Value,
    ) -> Result<serde_json::Value, CompositorDomainError>;

    /// Execute a sequence of engine commands atomically.
    fn batch(
        &mut self,
        steps: Vec<(String, serde_json::Value)>,
    ) -> Result<Vec<serde_json::Value>, CompositorDomainError>;

    /// Return current session state as a JSON value.
    fn info(&mut self) -> Result<serde_json::Value, CompositorDomainError>;

    /// Persist the active project to `ecproj_path`.
    fn save(&mut self, ecproj_path: &std::path::Path) -> Result<(), CompositorDomainError>;

    /// Disconnect and release all transport resources.
    fn close(&mut self) -> Result<(), CompositorDomainError>;

    /// Restore a PSD layer's anchor/position from an imported composition
    /// into the main layer, matching `set_layer_anchor_from_imported`:
    /// unresolvable layer IDs are skipped after reopening main comp 1, while
    /// EffectCraft command errors propagate.
    fn restore_layer_anchor(
        &mut self,
        imported_comp_id: u64,
        layer_index: usize,
        main_layer_id: u32,
    ) -> Result<(), CompositorDomainError>;

    /// Import the shared brush overlay asset and enable its 3D / motion-blur
    /// switches; returns the created layer id.
    fn import_brush_overlay(
        &mut self,
    ) -> Result<crate::taxonomy_compositor_vo::LayerId, CompositorDomainError>;

    /// Import the shared cursor overlay asset (`cursor.png`) and enable its
    /// 3D / motion-blur switches; returns the created layer id.
    fn import_cursor_overlay(
        &mut self,
    ) -> Result<crate::taxonomy_compositor_vo::LayerId, CompositorDomainError>;
}

/// EffectCraft session drive: run the full preparation pipeline over an
/// already-connected persistent session.
pub trait ICompositorEffectcraftSessionDriveProtocol: Send + Sync {
    /// Drive project setup, PSD import, per-layer timing, drag/brush
    /// keyframes, mask reveal, camera, save, and close over `session`.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when any session command fails, a
    /// manifest is invalid, or `cancel_check` signals cancellation.
    fn drive_session_preparation(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        cancel_check: &dyn Fn() -> Result<(), CompositorDomainError>,
        mask_reveal: &dyn ICompositorEffectcraftMaskRevealProtocol,
        params: SessionPreparationParams<'_>,
        is_fake: bool,
    ) -> Result<(), CompositorDomainError>;
}

/// EffectCraft mask reveal: rounded-rectangle (capsule) brush reveal.
///
/// Creates a shape layer with rounded rectangle (100% roundedness = capsule)
/// and animates its size along the sweep axis to reveal the underlying layer.
pub trait ICompositorEffectcraftMaskRevealProtocol: Send + Sync {
    /// Apply rounded-rectangle mask reveal to a target layer.
    ///
    /// Creates a shape layer at the start position, then keyframes its size
    /// along the sweep axis (horizontal or vertical) based on brush keyframes.
    ///
    /// # Arguments
    /// * `ecproj_path` - Path to EffectCraft project
    /// * `layer_id` - Target layer to reveal
    /// * `motion_kfs` - Motion keyframes (position per frame)
    /// * `brush_kfs` - Brush keyframes (size/pressure per frame)
    /// * `config` - Reveal configuration (sweep axis, fps, etc.)
    ///
    /// # Returns
    /// ID of the created shape layer (for reference/cleanup).
    ///
    /// # Errors
    /// Returns [`CompositorDomainError`] when the CLI invocation fails.
    fn apply_mask_reveal(
        &self,
        ecproj_path: &std::path::Path,
        layer: crate::taxonomy_compositor_vo::LayerTarget<'_>,
        motion_kfs: &[crate::taxonomy_compositor_vo::MotionKeyframeVO],
        brush_kfs: &[crate::taxonomy_compositor_vo::BrushKeyframeVO],
        config: &crate::taxonomy_compositor_vo::RoundedRectRevealConfig,
    ) -> Result<u32, CompositorDomainError>;

    /// Apply rounded-rectangle mask reveal through a persistent EffectCraft session.
    ///
    /// # Errors
    /// Returns [`CompositorDomainError`] when validation or any session command fails.
    fn apply_mask_reveal_session(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        layer_id: &str,
        motion_kfs: &[crate::taxonomy_compositor_vo::MotionKeyframeVO],
        brush_kfs: &[crate::taxonomy_compositor_vo::BrushKeyframeVO],
        config: &crate::taxonomy_compositor_vo::RoundedRectRevealConfig,
    ) -> Result<u32, CompositorDomainError>;
}
