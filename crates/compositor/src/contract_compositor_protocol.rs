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
//! implementation drives `effectcraft-cli` (v0.27.0, pinned in `scripts/ci.sh`)
//! over the persistent MCP stdio session, loading and persisting the same
//! `.ecproj` for the run.

use crate::taxonomy_compositor_error::{CompositorDomainError, EffectcraftError};
use crate::taxonomy_compositor_vo::{CompositedSceneVO, SessionPreparationParams};
use psd_shared::{EffectcraftTransportConfig, taxonomy_pipeline_state_vo::PipelineStage};

/// Borrowed drag/brush apply seams injected into the session drive.
///
/// Lives in the contract layer (not taxonomy) because it carries `dyn`
/// protocol trait objects (ARCH-S1-004 / AES401).
pub struct EffectcraftManifestApplySeams<'a> {
    /// Drag-manifest apply capability seam.
    pub drag_apply: &'a dyn ICompositorEffectcraftDragApplyProtocol,
    /// Brush-manifest apply capability seam.
    pub brush_apply: &'a dyn ICompositorEffectcraftBrushApplyProtocol,
}

/// Per-stage verbs the Compositor aggregate dispatches onto.
pub trait ICompositorProtocol: Send + Sync {
    /// Return whether one video pipeline is currently executing.
    fn active(&self) -> bool;

    /// Return the active pipeline stage.
    fn stage(&self) -> PipelineStage;

    /// Register a progress callback for pipeline stage events.
    fn set_progress_callback(&self, callback: crate::taxonomy_compositor_request::ProgressCallback);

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

    /// Render a single PNG frame from a prepared `.ecproj` via
    /// `effectcraft-cli render-frame`, returning the output path.
    ///
    /// Keeps the subprocess spawn behind the aggregate verb so surfaces never
    /// spawn `effectcraft-cli` directly (ARCH-S1-001).
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the spawn or render fails.
    fn render_frame(
        &self,
        ecproj_path: &std::path::Path,
        frame: u32,
        out_path: &std::path::Path,
    ) -> Result<std::path::PathBuf, CompositorDomainError>;
}

// ─── EffectCraft capability protocols (Phase 2) ───────────────────────────────
//
// The EffectCraft execution contract lives in the compositor crate: the
// orchestrator dispatches per-stage verbs to these seams, and the compositor
// implementation drives `effectcraft-cli` (v0.27.0) over the persistent MCP
// stdio session, loading and persisting the same `.ecproj` for the run.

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

    /// Import the shared brush overlay asset and enable its 3D and disable motion-blur
    /// switches; returns the created layer id.
    fn import_brush_overlay(
        &mut self,
    ) -> Result<crate::taxonomy_compositor_vo::LayerId, CompositorDomainError>;

    /// Import the shared cursor overlay asset (`cursor.png`) and enable its
    /// 3D enabled and motion-blur disabled; returns the created layer id.
    fn import_cursor_overlay(
        &mut self,
    ) -> Result<crate::taxonomy_compositor_vo::LayerId, CompositorDomainError>;
}

/// EffectCraft camera: create a 3D camera and apply camera keyframes from the
/// animator camera manifest.
pub trait ICompositorEffectcraftCameraProtocol: Send + Sync {
    /// Create the `Main Camera` layer over a persistent session and apply
    /// every `camera_keyframes` entry from `manifest_path` to it.
    ///
    /// A missing or malformed manifest (broken JSON, missing
    /// `camera_keyframes` array) logs a warning and applies no keyframes
    /// instead of failing the run.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the session command fails.
    fn apply_camera_keyframes_from_manifest_session(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        manifest_path: &std::path::Path,
        fps: f64,
    ) -> Result<usize, CompositorDomainError>;
}

/// EffectCraft MCP stdio transport: spawn the `effectcraft-cli mcp` child,
/// frame JSON-RPC 2.0 requests/responses, and enforce the read deadline.
pub trait ICompositorEffectcraftMcpTransportProtocol: Send {
    /// Spawn the headless `effectcraft-cli mcp` child and arm the pipes.
    ///
    /// # Errors
    ///
    /// Returns [`EffectcraftError`] when the child process cannot be spawned
    /// or its pipes are unavailable.
    fn spawn(&mut self) -> Result<(), EffectcraftError>;

    /// Kill and reap the child process, dropping the pipe handles.
    ///
    /// # Errors
    ///
    /// Returns [`EffectcraftError`] when killing or waiting on the child fails.
    fn close(&mut self) -> Result<(), EffectcraftError>;

    /// Send one `tools/call` JSON-RPC request and return the parsed engine
    /// result.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the session is not connected,
    /// the child dies, the response cannot be parsed, or the 65 s deadline
    /// elapses.
    fn call(
        &mut self,
        tool: &str,
        args: serde_json::Value,
    ) -> Result<serde_json::Value, CompositorDomainError>;
}

/// EffectCraft drag apply: animate dragged PSD layers and the cursor overlay
/// from the animator drag manifest.
pub trait ICompositorEffectcraftDragApplyProtocol: Send + Sync {
    /// Apply the drag manifest keyframes to `session`.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when the manifest references an
    /// unknown layer id or any session command fails.
    fn apply_drag_manifest(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        layer_mapping: &std::collections::HashMap<String, u32>,
        drag_manifest_path: &std::path::Path,
        fps_f64: f64,
        fit_transform: (f64, f64, f64),
        layer_active_ranges: &std::collections::HashMap<String, (f64, f64)>,
    ) -> Result<(), CompositorDomainError>;
}

/// EffectCraft brush apply: plan and apply brush overlay keyframes to a
/// persistent session.
pub trait ICompositorEffectcraftBrushApplyProtocol: Send + Sync {
    /// Apply the parsed brush manifest layers to `session`, clamping key times
    /// into each layer's active range first.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when any session command fails.
    fn apply_brush_manifest(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        layers: &[crate::taxonomy_compositor_vo::BrushLayerManifest],
        fps_f64: f64,
        fit_transform: (f64, f64, f64),
        cross_axes: &std::collections::HashMap<String, f64>,
        layer_active_ranges: &std::collections::HashMap<String, (f64, f64)>,
    ) -> Result<(), CompositorDomainError>;

    /// Clamp brush/motion keyframes into each layer's active range.
    fn clamp_brush_keyframes(
        &self,
        layers: &mut [crate::taxonomy_compositor_vo::BrushLayerManifest],
        fps_f64: f64,
        layer_active_ranges: &std::collections::HashMap<String, (f64, f64)>,
    );

    /// Apply already-clamped brush manifest layers to `session`.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when any session command fails.
    fn apply_ranged_brush_manifest(
        &self,
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        layers: &[crate::taxonomy_compositor_vo::BrushLayerManifest],
        fps_f64: f64,
        fit_transform: (f64, f64, f64),
        cross_axes: &std::collections::HashMap<String, f64>,
    ) -> Result<(), CompositorDomainError>;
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
        camera: &dyn ICompositorEffectcraftCameraProtocol,
        apply: EffectcraftManifestApplySeams<'_>,
        params: SessionPreparationParams<'_>,
    ) -> Result<(), CompositorDomainError>;
}

/// EffectCraft mask reveal: rounded-rectangle (capsule) brush reveal.
///
/// Creates a shape layer with rounded rectangle (100% roundedness = capsule)
/// and animates its size along the sweep axis to reveal the underlying layer.
pub trait ICompositorEffectcraftMaskRevealProtocol: Send + Sync {
    /// Apply rounded-rectangle mask reveal through a persistent EffectCraft session.
    ///
    /// Creates a shape layer at the start position, then keyframes its size
    /// along the sweep axis (horizontal or vertical) based on brush keyframes.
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
