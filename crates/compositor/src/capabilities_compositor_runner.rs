//! Compositor capability implementing the `ICompositorProtocol` seam.
//!
//! Owns the per-stage verb implementations (`prepare_scene`, `cancel`)
//! that the agent's `execute` dispatch arm delegates to.
//!
//! `prepare_scene` drives the full EffectCraft pipeline: it reserves a run,
//! builds the scripting and animator manifests, creates the `.ecproj`,
//! imports the PSD layers, applies per-layer timing, and returns a
//! `CompositedSceneVO` describing the run-static scene. The intended
//! downstream consumer is the EffectCraft render queue.
//!
//! This capability does NOT call `effectcraft-cli render`. Rendering is
//! intended to be performed by the EffectCraft render queue; integration
//! and MP4 output configuration have not yet been implemented.

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_animator::taxonomy_animator_request::AnimatorRequestVO;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::taxonomy_scripting_request::{ScriptingOperationVO, ScriptingRequestVO};
use psd_scripting::taxonomy_scripting_vo::ScriptingManifest;
use psd_shared::taxonomy_common_constant::{
    BRUSH_MANIFEST_FILE, CAMERA_MANIFEST_FILE, DRAG_MANIFEST_FILE, SCRIPTING_MANIFEST_FILE,
};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use psd_shared::taxonomy_pipeline_state_error::PipelineCancelledError;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftBrushApplyProtocol, ICompositorEffectcraftCameraProtocol,
    ICompositorEffectcraftDragApplyProtocol, ICompositorEffectcraftMaskRevealProtocol,
    ICompositorEffectcraftSessionProtocol, ICompositorProtocol,
};
use crate::taxonomy_compositor_constant::{
    COMP_HEIGHT_F32, COMP_HEIGHT_PX, COMP_WIDTH_F32, COMP_WIDTH_PX, ECPROJ_FILE_NAME,
};
use crate::taxonomy_compositor_error::{
    CompositorDomainError, CompositorError, RunReservationError,
};
use crate::taxonomy_compositor_request::ProgressCallback;
use crate::taxonomy_compositor_vo::{
    BuildSceneVoParams, CanvasRect, CompositedSceneVO, CompositorCapabilityParams, ManifestPaths,
    ScreenSpaceTransform, SessionPreparationParams,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Mutable run-lifecycle fields for one `CompositorCapability` instance.
#[derive(Default)]
struct CompositorRunState {
    active: bool,
    cancel_requested: bool,
    stage: PipelineStage,
    progress_callback: Option<ProgressCallback>,
}

/// Releases the run reservation on drop.
struct RunReservationGuard<'a> {
    state: &'a Mutex<CompositorRunState>,
}

impl Drop for RunReservationGuard<'_> {
    fn drop(&mut self) {
        if let Ok(mut guard) = self.state.lock() {
            guard.active = false;
            guard.stage = PipelineStage::Idle;
        }
    }
}

/// Per-stage Compositor verbs: prepare, cancel, progress.
pub struct CompositorCapability {
    scripting: Arc<dyn ScriptingAggregate>,
    animator: Arc<dyn AnimatorAggregate>,
    ec_mask_reveal: Arc<dyn ICompositorEffectcraftMaskRevealProtocol>,
    ec_camera: Arc<dyn ICompositorEffectcraftCameraProtocol>,
    ec_drag_apply: Arc<dyn ICompositorEffectcraftDragApplyProtocol>,
    ec_brush_apply: Arc<dyn ICompositorEffectcraftBrushApplyProtocol>,
    /// Per-run persistent EffectCraft session.
    ///
    /// `Default` (not connected) keeps `new()` backwards-compatible; the
    /// composition root injects a live session via `with_session`. The
    /// production transport is `McpStdio` (persistent headless JSON-RPC
    /// over stdio, requires `effectcraft-cli` on PATH); `Fake` is the
    /// in-memory test transport selected explicitly via
    /// `EffectcraftSession::with_fake_transport()`.
    /// A `Mutex` (not an interior-mutability-free design) is required
    /// because the protocol method is `&self`; drop the mutex when the
    /// protocol can take `&mut self`.
    session: Mutex<crate::EffectcraftSession>,
    injected_fake: bool,
    state: Mutex<CompositorRunState>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl ICompositorProtocol for CompositorCapability {
    fn active(&self) -> bool {
        self.state.lock().map(|st| st.active).unwrap_or(false)
    }

    fn stage(&self) -> PipelineStage {
        self.state
            .lock()
            .map(|st| st.stage)
            .unwrap_or(PipelineStage::Idle)
    }

    fn set_progress_callback(&self, callback: ProgressCallback) {
        if let Ok(mut st) = self.state.lock() {
            st.progress_callback = Some(callback);
        }
    }

    fn cancel(&self) {
        if let Ok(mut st) = self.state.lock() {
            st.cancel_requested = true;
        }
    }

    fn prepare_scene(
        &self,
        psd_path: &Path,
        work_dir: &Path,
        _background: Option<&str>,
        effectcraft_transport: Option<EffectcraftTransportConfig>,
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        let _guard = self.acquire_run(true)?;
        self.execute_preparation(psd_path, work_dir, effectcraft_transport)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CompositorCapability {
    /// Construct the capability from its injected upstream aggregates and
    /// EffectCraft subsystem protocols.
    #[must_use]
    pub fn new(params: CompositorCapabilityParams) -> Self {
        Self {
            scripting: params.scripting,
            animator: params.animator,
            ec_mask_reveal: params.ec_mask_reveal,
            ec_camera: params.ec_camera,
            ec_drag_apply: params.ec_drag_apply,
            ec_brush_apply: params.ec_brush_apply,
            session: Mutex::new(crate::EffectcraftSession::default()),
            injected_fake: false,
            state: Mutex::new(CompositorRunState::default()),
        }
    }

    /// Attach the persistent EffectCraft session owned by the composition
    /// root. The session is
    /// unconnected here; `execute_preparation` connects and closes it per
    /// run when the resolved transport is persistent.
    pub fn with_session(mut self, session: crate::EffectcraftSession) -> Self {
        self.injected_fake = session.transport() == EffectcraftTransportConfig::Fake;
        if let Ok(mut guard) = self.session.lock() {
            *guard = session;
        }
        self
    }

    fn lock_state(
        &self,
    ) -> Result<std::sync::MutexGuard<'_, CompositorRunState>, CompositorDomainError> {
        self.state.lock().map_err(|_| {
            CompositorDomainError::Compositor(CompositorError::new(
                "Compositor run state lock poisoned",
            ))
        })
    }

    fn acquire_run(&self, new_run: bool) -> Result<RunReservationGuard<'_>, CompositorDomainError> {
        let mut st = self.lock_state()?;
        if st.active {
            return Err(CompositorDomainError::RunReservation(
                RunReservationError::new("A compositor pipeline already processes one video"),
            ));
        }
        st.active = true;
        if new_run {
            st.cancel_requested = false;
        }
        drop(st);
        Ok(RunReservationGuard { state: &self.state })
    }

    fn emit_progress(&self, stage: PipelineStage, current: u64, total: u64, message: &str) {
        let snapshot = PipelineProgress {
            stage,
            current,
            total,
            message: message.to_owned(),
        };
        let callback = {
            let Ok(mut st) = self.state.lock() else {
                return;
            };
            st.stage = stage;
            st.progress_callback.clone()
        };
        if let Some(cb) = callback {
            cb(&snapshot);
        }
    }

    fn ensure_not_cancelled(&self) -> Result<(), CompositorDomainError> {
        if !self.lock_state()?.cancel_requested {
            return Ok(());
        }
        self.emit_progress(
            PipelineStage::Cancelled,
            0,
            0,
            "Sequential compositing cancelled by the caller",
        );
        Err(CompositorDomainError::PipelineCancelled(
            PipelineCancelledError::new("Sequential compositing cancelled"),
        ))
    }

    fn validate_psd_source(psd_path: &Path) -> Result<PathBuf, CompositorDomainError> {
        let resolved = psd_path.canonicalize().map_err(|err| {
            CompositorDomainError::Io(format!(
                "PSD input not found ({}): {err}",
                psd_path.display()
            ))
        })?;
        if !resolved.is_file() {
            return Err(CompositorDomainError::Io(format!(
                "PSD input not found: {}",
                resolved.display()
            )));
        }
        let ext = resolved
            .extension()
            .and_then(|s| s.to_str())
            .map(str::to_ascii_lowercase);
        if ext.as_deref() != Some("psd") {
            let suffix = resolved.extension().and_then(|s| s.to_str()).unwrap_or("");
            return Err(CompositorDomainError::Validation(format!(
                "Unsupported PSD extension: .{suffix}. Only .psd files are supported."
            )));
        }
        Ok(resolved)
    }

    fn generate_manifests(
        &self,
        source_path: &Path,
        manifest_dir: &Path,
    ) -> Result<ManifestPaths, CompositorDomainError> {
        let scripting_manifest_path = manifest_dir.join(SCRIPTING_MANIFEST_FILE);
        let camera_manifest_path = manifest_dir.join(CAMERA_MANIFEST_FILE);
        let brush_manifest_path = manifest_dir.join(BRUSH_MANIFEST_FILE);
        let drag_manifest_path = manifest_dir.join(DRAG_MANIFEST_FILE);

        let psd_str = source_path.to_string_lossy().into_owned();
        let scripting_out = scripting_manifest_path.to_string_lossy().into_owned();

        self.emit_progress(PipelineStage::Planning, 0, 0, "Building scripting manifest");
        let scripting_req = ScriptingRequestVO {
            operation: ScriptingOperationVO::Orchestrate,
            psd_path: Some(PsdFilePathVO::new(psd_str.clone())),
            output_path: Some(ManifestPathVO::new(scripting_out.clone())),
            ..ScriptingRequestVO::default()
        };
        self.scripting.execute(scripting_req).map_err(|err| {
            CompositorDomainError::Compositor(CompositorError::new(err.to_string()))
        })?;
        self.ensure_not_cancelled()?;

        self.emit_progress(
            PipelineStage::Animating,
            0,
            0,
            "Building camera/brush/drag manifests",
        );
        let animator_out = manifest_dir
            .join("animator-manifest.json")
            .to_string_lossy()
            .into_owned();
        let animator_req = AnimatorRequestVO::orchestrate(FilePath::new(scripting_out))
            .with_output_path(FilePath::new(animator_out))
            .with_psd_path(FilePath::new(psd_str));
        self.animator.execute(animator_req).map_err(|err| {
            CompositorDomainError::Compositor(CompositorError::new(err.to_string()))
        })?;
        self.ensure_not_cancelled()?;

        Ok(ManifestPaths {
            scripting: scripting_manifest_path,
            camera: camera_manifest_path,
            brush: brush_manifest_path,
            drag: drag_manifest_path,
        })
    }

    fn build_scene_vo(
        params: BuildSceneVoParams,
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        let screen_transform = ScreenSpaceTransform::from_source_bounds(
            (0.0, 0.0, COMP_WIDTH_F32, COMP_HEIGHT_F32),
            (0.0, 0.0, COMP_WIDTH_F32, COMP_HEIGHT_F32),
            1.0,
        )
        .map_err(|e| {
            CompositorDomainError::Validation(format!("invalid canonical canvas bounds: {e}"))
        })?;
        Ok(CompositedSceneVO {
            source_path: params.source_path,
            work_dir: params.work_dir,
            ecproj_path: params.ecproj_path,
            scripting_manifest_path: params.scripting_manifest_path,
            total_frames: params.total_frames,
            fps: params.fps,
            output_size: (COMP_WIDTH_PX, COMP_HEIGHT_PX),
            manifest_layers: params.manifest_layers,
            doc_canvas_rect: CanvasRect::new(0.0, 0.0, COMP_WIDTH_F32, COMP_HEIGHT_F32),
            screen_transform,
        })
    }
    /// Drive the full EffectCraft pipeline over the persistent session:
    /// create project, import, apply timing, keyframes, and camera, then
    /// save. Returns the composed scene descriptor.
    pub(crate) fn execute_preparation(
        &self,
        psd_path: &Path,
        work_dir: &Path,
        cli_transport: Option<EffectcraftTransportConfig>,
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        let source_path = Self::validate_psd_source(psd_path)?;

        // Manifests are written flat into the work dir (no `manifest/`
        // subfolder) so the debug layout stays a single flat level:
        // <work_dir>/{scripting,camera,brush,drag,animator}-manifest.json.
        let manifest_dir = work_dir;
        let ecproj_path = work_dir.join(ECPROJ_FILE_NAME);

        let ManifestPaths {
            scripting: scripting_manifest_path,
            camera: camera_manifest_path,
            brush: brush_manifest_path,
            drag: drag_manifest_path,
        } = self.generate_manifests(&source_path, manifest_dir)?;

        let scripting_raw = std::fs::read_to_string(&scripting_manifest_path).map_err(|e| {
            CompositorDomainError::Io(format!(
                "failed to read scripting manifest '{}': {e}",
                scripting_manifest_path.display()
            ))
        })?;
        let scripting_manifest: ScriptingManifest =
            serde_json::from_str(&scripting_raw).map_err(|e| {
                CompositorDomainError::Validation(format!("invalid scripting manifest JSON: {e}"))
            })?;

        let fps_f64 = scripting_manifest.fps;
        if !fps_f64.is_finite() || fps_f64 <= 0.0 {
            return Err(CompositorDomainError::Validation(format!(
                "scripting manifest fps must be finite and positive, got {fps_f64}"
            )));
        }
        let total_frames_u64 = scripting_manifest.total_frames;
        if total_frames_u64 == 0 {
            return Err(CompositorDomainError::Validation(
                "scripting manifest total_frames must be positive".to_owned(),
            ));
        }
        let duration_sec = total_frames_u64 as f64 / fps_f64;
        let manifest_layers = scripting_manifest.layers;
        let manifest_canvas = scripting_manifest
            .canvas
            .map(|canvas| (canvas.width, canvas.height));

        self.emit_progress(
            PipelineStage::Compositing,
            0,
            total_frames_u64,
            "Creating EffectCraft project",
        );

        let env_selected =
            std::env::var("EFFECTCRAFT_TRANSPORT").is_ok_and(|raw| !raw.trim().is_empty());
        let transport = if cli_transport.is_none() && !env_selected && self.injected_fake {
            EffectcraftTransportConfig::Fake
        } else {
            crate::EffectcraftSession::resolve_transport(cli_transport.map(|c| c.as_cli_value()))
        };
        self.drive_persistent_session(
            transport,
            SessionPreparationParams {
                ecproj_path: &ecproj_path,
                source_path: &source_path,
                fps_f64,
                duration_sec,
                total_frames: total_frames_u64,
                manifest_layers: &manifest_layers,
                manifest_canvas,
                camera_manifest_path: &camera_manifest_path,
                brush_manifest_path: &brush_manifest_path,
                drag_manifest_path: &drag_manifest_path,
            },
        )?;
        self.ensure_not_cancelled()?;

        let scene = Self::build_scene_vo(BuildSceneVoParams {
            source_path,
            work_dir: work_dir.to_path_buf(),
            ecproj_path,
            scripting_manifest_path,
            total_frames: total_frames_u64 as u32,
            fps: fps_f64 as f32,
            manifest_layers,
        })?;
        scene
            .validate()
            .map_err(CompositorDomainError::Validation)?;
        Ok(scene)
    }

    /// Connect the per-run EffectCraft session and drive the preparation
    /// loop. Best-effort `close()` on any mid-drive error so a failed run
    /// never leaks the spawned MCP child.
    fn drive_persistent_session(
        &self,
        transport: EffectcraftTransportConfig,
        params: SessionPreparationParams<'_>,
    ) -> Result<(), CompositorDomainError> {
        let mut session = self.session.lock().map_err(|_| {
            CompositorDomainError::Compositor(CompositorError::new(
                "EffectCraft session lock poisoned",
            ))
        })?;
        match transport {
            EffectcraftTransportConfig::Fake => {
                #[cfg(any(test, feature = "fake"))]
                {
                    *session = crate::EffectcraftSession::with_fake_transport();
                    session.configure_fake_layers(params.manifest_layers);
                }
                #[cfg(not(any(test, feature = "fake")))]
                {
                    session.connect(transport)?;
                }
            }
            EffectcraftTransportConfig::McpStdio => session.connect(transport)?,
        }
        let drive = crate::capabilities_compositor_session_drive::CapabilitiesCompositorEffectcraftSessionDrive::new();
        let cancel_check = || self.ensure_not_cancelled();
        if let Err(err) =
            crate::contract_compositor_protocol::ICompositorEffectcraftSessionDriveProtocol::drive_session_preparation(
                &drive,
                &mut *session,
                &cancel_check,
                &*self.ec_mask_reveal,
                &*self.ec_camera,
                crate::taxonomy_compositor_vo::EffectcraftManifestApplySeams {
                    drag_apply: &*self.ec_drag_apply,
                    brush_apply: &*self.ec_brush_apply,
                },
                params,
            )
        {
            if let Err(close_err) = session.close() {
                tracing::warn!("EffectCraft session close after drive failure failed: {close_err}");
            }
            return Err(err);
        }
        Ok(())
    }
}
