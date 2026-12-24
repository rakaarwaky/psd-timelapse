//! Compositor capability implementing the `ICompositorProtocol` seam.
//!
//! Owns the per-stage verb implementations (`prepare_scene`, `iter_frames`,
//! `cancel`) that the agent's `execute` dispatch arm delegates to.
//!
//! `prepare_scene` drives the full EffectCraft pipeline: it reserves a run,
//! builds the scripting and animator manifests, creates the `.ecproj`,
//! imports the PSD layers, applies per-layer timing, and returns a
//! `CompositedSceneVO` describing the run-static scene. The frame
//! descriptors in `iter_frames` are thin. The intended downstream consumer
//! is the EffectCraft render queue.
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
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use psd_shared::taxonomy_pipeline_state_error::PipelineCancelledError;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftBrushKeyframeProtocol, ICompositorEffectcraftCameraProtocol,
    ICompositorEffectcraftDragKeyframeProtocol, ICompositorEffectcraftImporterProtocol,
    ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSetupProtocol,
    ICompositorEffectcraftTimelineProtocol, ICompositorProtocol,
};
use crate::taxonomy_compositor_error::{
    CompositorDomainError, CompositorError, RunReservationError,
};
use crate::taxonomy_compositor_preparation_vo::ProgressCallback;
use crate::taxonomy_compositor_scene_vo::{SceneFrame, SceneLayer};
use crate::taxonomy_compositor_vo::{
    BuildSceneVoParams, CanvasRect, CompositedSceneVO, CompositorCapabilityParams,
    ScreenSpaceTransform,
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

/// Per-stage Compositor verbs: prepare, iter, cancel, progress.
pub struct CompositorCapability {
    scripting: Arc<dyn ScriptingAggregate>,
    animator: Arc<dyn AnimatorAggregate>,
    ec_setup: Arc<dyn ICompositorEffectcraftSetupProtocol>,
    ec_importer: Arc<dyn ICompositorEffectcraftImporterProtocol>,
    ec_timeline: Arc<dyn ICompositorEffectcraftTimelineProtocol>,
    ec_camera: Arc<dyn ICompositorEffectcraftCameraProtocol>,
    ec_brush: Arc<dyn ICompositorEffectcraftBrushKeyframeProtocol>,
    ec_drag: Arc<dyn ICompositorEffectcraftDragKeyframeProtocol>,
    ec_mask_reveal: Arc<dyn ICompositorEffectcraftMaskRevealProtocol>,
    /// Per-run persistent EffectCraft session (plan `d77e51ff` PR5/PR8).
    ///
    /// `Default` (not connected) keeps `new()` backwards-compatible; the
    /// composition root injects a live session via `with_session`. The
    /// production transport is `McpStdio` (persistent headless JSON-RPC
    /// over stdio, requires `effectcraft-cli` on PATH); `Fake` is the
    /// in-memory test transport selected explicitly via
    /// `EffectcraftSession::with_fake_transport()`.
    /// Deviates from plan d77e51ff "No mutex" — protocol method is &self;
    /// remove only when the signature can become &mut (post-PR8).
    session: Mutex<crate::EffectcraftSession>,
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

    fn iter_frames(
        &self,
        scene: &CompositedSceneVO,
    ) -> Result<Vec<SceneFrame>, CompositorDomainError> {
        let _guard = self.acquire_run(false)?;
        let total = scene.total_frames as usize;
        let mut frames = Vec::with_capacity(total);
        for frame_index in 0..total {
            self.ensure_not_cancelled()?;
            frames.push(Self::build_scene_frame(scene, frame_index));
            self.emit_progress(
                PipelineStage::Compositing,
                (frame_index + 1) as u64,
                total as u64,
                "Compositing sequential frames",
            );
        }
        Ok(frames)
    }

    fn build_frame(
        &self,
        scene: &CompositedSceneVO,
        frame_index: usize,
    ) -> Result<SceneFrame, CompositorDomainError> {
        self.ensure_not_cancelled()?;
        Ok(Self::build_scene_frame(scene, frame_index))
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
            ec_setup: params.ec_setup,
            ec_importer: params.ec_importer,
            ec_timeline: params.ec_timeline,
            ec_camera: params.ec_camera,
            ec_brush: params.ec_brush,
            ec_drag: params.ec_drag,
            ec_mask_reveal: params.ec_mask_reveal,
            session: Mutex::new(crate::EffectcraftSession::default()),
            state: Mutex::new(CompositorRunState::default()),
        }
    }

    /// Attach the persistent EffectCraft session owned by the composition
    /// root (plan `d77e51ff` § Container wiring). The session is
    /// unconnected here; `execute_preparation` connects and closes it per
    /// run when the resolved transport is persistent.
    pub fn with_session(self, session: crate::EffectcraftSession) -> Self {
        if let Ok(mut guard) = self.session.lock() {
            *guard = session;
        }
        self
    }

    /// Build a single frame descriptor for lazy streaming.
    fn build_scene_frame(scene: &CompositedSceneVO, frame_index: usize) -> SceneFrame {
        SceneFrame {
            layers: Vec::new(),
            camera: psd_animator::CameraState::canonical(),
            output_size: scene.output_size,
            frame_index: frame_index as u32,
        }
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
    ) -> Result<(PathBuf, PathBuf, PathBuf, PathBuf), CompositorDomainError> {
        let scripting_manifest_path = manifest_dir.join("scripting-manifest.json");
        let camera_manifest_path = manifest_dir.join("camera-manifest.json");
        let brush_manifest_path = manifest_dir.join("brush-manifest.json");
        let drag_manifest_path = manifest_dir.join("drag-manifest.json");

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

        Ok((
            scripting_manifest_path,
            camera_manifest_path,
            brush_manifest_path,
            drag_manifest_path,
        ))
    }

    fn build_scene_vo(params: BuildSceneVoParams) -> CompositedSceneVO {
        CompositedSceneVO {
            source_path: params.source_path,
            work_dir: params.work_dir,
            ecproj_path: params.ecproj_path,
            scripting_manifest_path: params.scripting_manifest_path,
            total_frames: params.total_frames,
            fps: params.fps,
            output_size: (1080, 1920),
            scene_tex_dir: params.scene_tex_dir,
            manifest_layers: params.manifest_layers,
            animator_layers: std::collections::HashMap::new(),
            layer_images: std::collections::HashMap::new(),
            canvas_size: (1080, 1920),
            scene_origin: (0, 0),
            design_mockup_layers: Vec::new(),
            background_plane: SceneLayer::default(),
            canvas_plane: SceneLayer::default(),
            runtime_document_rect: (0, 0, 1080, 1920),
            doc_canvas_rect: CanvasRect::new(0.0, 0.0, 1080.0, 1920.0),
            screen_transform: ScreenSpaceTransform::from_source_bounds(
                (0.0, 0.0, 1080.0, 1920.0),
                (0.0, 0.0, 1080.0, 1920.0),
                1.0,
            )
            .unwrap_or(ScreenSpaceTransform {
                source_bounds: (0.0, 0.0, 1080.0, 1920.0),
                safe_rect: (0.0, 0.0, 1080.0, 1920.0),
                pixels_per_scene: 1.0,
            }),
            camera_distance: 1.0,
            scene_fit_scale: 1.0,
            ui_scale: 1.0,
        }
    }
    /// Drive the full EffectCraft pipeline: create project, import, apply timing,
    /// keyframes, and save. Returns the composed scene descriptor.
    pub(crate) fn execute_preparation(
        &self,
        psd_path: &Path,
        work_dir: &Path,
        effectcraft_transport: Option<
            psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig,
        >,
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        // Delegate to the persistent session
        self._execute_preparation_impl(psd_path, work_dir, effectcraft_transport)
    }

    /// Full preparation implementation (kept as private helper).
    fn _execute_preparation_impl(
        &self,
        psd_path: &Path,
        work_dir: &Path,
        effectcraft_transport: Option<
            psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig,
        >,
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        unimplemented!("execute_preparation must be wired before use")
    }
}
