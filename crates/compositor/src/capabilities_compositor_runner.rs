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
    ICompositorEffectcraftMaskRevealProtocol, ICompositorEffectcraftSessionProtocol,
    ICompositorEffectcraftSetupProtocol, ICompositorEffectcraftTimelineProtocol,
    ICompositorProtocol,
};
use crate::taxonomy_compositor_constant::BRUSH_ASSET_SIZE_PX;
use crate::taxonomy_compositor_error::{
    CompositorDomainError, CompositorError, RunReservationError,
};
use crate::taxonomy_compositor_preparation_vo::ProgressCallback;
use crate::taxonomy_compositor_scene_vo::{SceneFrame, SceneLayer};
use crate::taxonomy_compositor_vo::{
    BuildSceneVoParams, CanvasRect, CompositedSceneVO, CompositorCapabilityParams,
    ScreenSpaceTransform, SessionPreparationParams,
};
use crate::utility_effectcraft_runner::{
    brush_cross_axes, compute_psd_fit_transform, layer_manifest_key, mask_reveal_config_for_layer,
    parse_brush_manifest, parse_effectcraft_layer_id, session_apply_camera_manifest,
    session_apply_drag_manifest, session_apply_scalar_keyframe, session_apply_vec3_keyframe,
    session_comp_new_params, session_timing_params,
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
    /// composition root injects a live session via `with_session`. Default
    /// transport is `McpStdio` (persistent); `Subprocess` (per-capability
    /// protocols) is used on explicit selection or automatic fallback when
    /// persistent `connect()` fails.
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

    fn execute_preparation(
        &self,
        psd_path: &Path,
        work_dir: &Path,
        cli_transport: Option<EffectcraftTransportConfig>,
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        let source_path = Self::validate_psd_source(psd_path)?;

        let manifest_dir = work_dir.join("manifest");
        let ecproj_path = work_dir.join("psd-timelapse.ecproj");
        std::fs::create_dir_all(&manifest_dir).map_err(|e| {
            CompositorDomainError::Io(format!(
                "failed to create manifest directory '{}': {e}",
                manifest_dir.display()
            ))
        })?;

        let (
            scripting_manifest_path,
            camera_manifest_path,
            brush_manifest_path,
            drag_manifest_path,
        ) = self.generate_manifests(&source_path, &manifest_dir)?;

        let scripting_raw = std::fs::read_to_string(&scripting_manifest_path).map_err(|e| {
            CompositorDomainError::Io(format!(
                "failed to read scripting manifest '{}': {e}",
                scripting_manifest_path.display()
            ))
        })?;
        let scripting_json: serde_json::Value =
            serde_json::from_str(&scripting_raw).map_err(|e| {
                CompositorDomainError::Validation(format!("invalid scripting manifest JSON: {e}"))
            })?;

        let fps_f64 = scripting_json
            .get("fps")
            .and_then(|v| v.as_f64())
            .filter(|f| *f > 0.0)
            .unwrap_or(30.0);
        let total_frames_u64 = scripting_json
            .get("total_frames")
            .and_then(|v| v.as_u64())
            .filter(|n| *n > 0)
            .unwrap_or(1);
        let duration_sec = total_frames_u64 as f64 / fps_f64;
        let manifest_layers = scripting_json
            .get("layers")
            .and_then(|v| v.as_array())
            .cloned()
            .unwrap_or_default();
        let psd_w = scripting_json
            .get("canvas")
            .and_then(|c| c.get("width"))
            .and_then(|v| v.as_f64())
            .unwrap_or(1080.0);
        let psd_h = scripting_json
            .get("canvas")
            .and_then(|c| c.get("height"))
            .and_then(|v| v.as_f64())
            .unwrap_or(1920.0);
        // Fallback fit. The authoritative fit — the one the importer
        // actually used to place the footage layers in the 1080×1920
        // composition — is re-derived from the imported composition's real
        // size in the subprocess branch below, because the PSD document
        // (e.g. 1500×1500) generally differs from the manifest's canvas
        // (or the 1080×1920 default when the manifest carries none). Using
        // this fallback for the matte/brush/drag keyframes while the footage
        // is placed with the imported-comp fit is exactly the miss-location
        // bug this branch corrects.
        let mut fit_transform = compute_psd_fit_transform(psd_w, psd_h, 1080.0, 1920.0);

        self.emit_progress(
            PipelineStage::Compositing,
            0,
            total_frames_u64,
            "Creating EffectCraft project",
        );

        let transport = crate::EffectcraftSession::resolve_transport_override(cli_transport);
        let use_persistent = self.try_drive_persistent_session(
            transport,
            SessionPreparationParams {
                ecproj_path: &ecproj_path,
                source_path: &source_path,
                fps_f64,
                duration_sec,
                total_frames: total_frames_u64,
                manifest_layers: &manifest_layers,
                camera_manifest_path: &camera_manifest_path,
                brush_manifest_path: &brush_manifest_path,
                drag_manifest_path: &drag_manifest_path,
            },
        )?;

        if !use_persistent {
            // Subprocess (explicit selection or automatic fallback when
            // persistent connect fails): unchanged per-capability protocol
            // invocation, one `effectcraft-cli` process per call.
            self.ec_setup.create_effectcraft_comp(
                &ecproj_path,
                fps_f64 as u32,
                duration_sec,
                &source_path,
            )?;
            self.ensure_not_cancelled()?;

            self.emit_progress(
                PipelineStage::Compositing,
                1,
                total_frames_u64,
                "Importing PSD layers",
            );
            let layer_mapping = self
                .ec_importer
                .import_psd_layers(&ecproj_path, &source_path)?;
            self.ensure_not_cancelled()?;

            // Re-derive the fit transform from the imported composition's real
            // size so the matte/brush/drag keyframes land in the same comp
            // space the importer used to place the footage layers. The
            // manifest-canvas fit computed above is a fallback (identity when
            // the manifest carries no canvas) and is not what actually placed
            // the footage.
            if let Ok((imp_w, imp_h)) = self.ec_importer.imported_comp_size(&ecproj_path) {
                fit_transform = compute_psd_fit_transform(imp_w, imp_h, 1080.0, 1920.0);
            }

            self.emit_progress(
                PipelineStage::Compositing,
                2,
                total_frames_u64,
                "Applying layer timing",
            );
            for layer_value in &manifest_layers {
                let layer_id = layer_value
                    .get("id")
                    .and_then(|v| v.as_str())
                    .unwrap_or_default();
                let visible_range = layer_value.get("visible_range").and_then(|v| v.as_array());
                let start_frame = visible_range
                    .and_then(|r| r.first())
                    .and_then(|v| v.as_u64())
                    .unwrap_or(0);
                if let Some(ec_layer_id) = layer_mapping.get(layer_id) {
                    self.ec_timeline.apply_timeline(
                        &ecproj_path,
                        crate::taxonomy_compositor_vo::LayerTarget::Id(u64::from(*ec_layer_id)),
                        start_frame as f64 / fps_f64,
                        duration_sec,
                        duration_sec,
                    )?;
                }
            }
            self.ensure_not_cancelled()?;

            self.emit_progress(
                PipelineStage::Compositing,
                3,
                total_frames_u64,
                "Applying keyframes",
            );
            if drag_manifest_path.is_file() {
                self.ec_drag.apply_drag_keyframes(
                    &ecproj_path,
                    &*self.ec_importer,
                    &layer_mapping,
                    &drag_manifest_path,
                    fps_f64,
                    fit_transform,
                )?;
            }
            if brush_manifest_path.is_file() {
                let cross_axes = brush_cross_axes(&manifest_layers, fit_transform);
                self.ec_brush.apply_brush_keyframes(
                    &ecproj_path,
                    &*self.ec_importer,
                    &brush_manifest_path,
                    fps_f64,
                    fit_transform,
                    &cross_axes,
                )?;
                let brush_layers = parse_brush_manifest(&brush_manifest_path)?;
                for brush_layer in &brush_layers {
                    if brush_layer.motion_keyframes.is_empty() {
                        continue;
                    }
                    let Some(&ec_layer_id) = layer_mapping.get(&brush_layer.layer_id) else {
                        tracing::warn!(
                            "brush layer '{}' missing from layer_mapping; skipping mask reveal",
                            brush_layer.layer_id
                        );
                        continue;
                    };
                    {
                        let reveal_config = mask_reveal_config_for_layer(
                            &brush_layer.layer_id,
                            &manifest_layers,
                            &brush_layer.motion_keyframes,
                            fps_f64,
                            fit_transform,
                        );
                        self.ec_mask_reveal.apply_mask_reveal(
                            &ecproj_path,
                            crate::taxonomy_compositor_vo::LayerTarget::Id(u64::from(ec_layer_id)),
                            &brush_layer.motion_keyframes,
                            &brush_layer.brush_keyframes,
                            &reveal_config,
                        )?;
                    }
                }
            }

            self.emit_progress(
                PipelineStage::Compositing,
                4,
                total_frames_u64,
                "Applying camera",
            );
            if camera_manifest_path.is_file() {
                let camera_id = self.ec_camera.add_camera(&ecproj_path)?;
                self.ec_camera.apply_camera_keyframes_from_manifest(
                    &ecproj_path,
                    camera_id,
                    &camera_manifest_path,
                    fps_f64,
                )?;
            }

            self.emit_progress(
                PipelineStage::Compositing,
                5,
                total_frames_u64,
                "Saving EffectCraft composition",
            );
            self.ec_setup.save_project(&ecproj_path)?;
        }
        self.ensure_not_cancelled()?;

        let scene = Self::build_scene_vo(BuildSceneVoParams {
            source_path,
            work_dir: work_dir.to_path_buf(),
            ecproj_path: ecproj_path.clone(),
            scripting_manifest_path,
            total_frames: total_frames_u64 as u32,
            fps: fps_f64 as f32,
            scene_tex_dir: manifest_dir,
            manifest_layers,
        });
        scene
            .validate()
            .map_err(CompositorDomainError::Validation)?;
        Ok(scene)
    }

    /// Attempt to connect and drive the persistent EffectCraft session.
    ///
    /// Returns `Ok(true)` if the persistent path (Fake, McpStdio, or
    /// BridgeTcp) ran, or `Ok(false)` if `Subprocess` should run (either
    /// explicitly selected or via fallback when persistent `connect()` fails).
    fn try_drive_persistent_session(
        &self,
        transport: EffectcraftTransportConfig,
        params: SessionPreparationParams<'_>,
    ) -> Result<bool, CompositorDomainError> {
        let mut session = self.session.lock().map_err(|_| {
            CompositorDomainError::Compositor(CompositorError::new(
                "EffectCraft session lock poisoned",
            ))
        })?;
        if transport == EffectcraftTransportConfig::Fake {
            // Swap in the in-memory session (test-only code path,
            // plan d77e51ff PR6); `connect` stays a no-op on Fake.
            *session = crate::EffectcraftSession::with_fake_transport();
        } else if session.transport() != crate::EffectcraftTransport::Fake {
            if !matches!(
                transport,
                EffectcraftTransportConfig::McpStdio | EffectcraftTransportConfig::BridgeTcp
            ) {
                // Explicit `Subprocess` selection: per-capability path.
                return Ok(false);
            }
            let bridge_addr = (transport == EffectcraftTransportConfig::BridgeTcp)
                .then(|| {
                    std::env::var_os("EFFECTCRAFT_BRIDGE_ADDR")
                        .map(|a| a.into_string())
                        .into_iter()
                        .flatten()
                        .find(|a| !a.is_empty())
                })
                .flatten();
            let bridge_token = std::env::var_os("EFFECTCRAFT_CONTROL_TOKEN")
                .map(|t| t.into_string())
                .into_iter()
                .flatten()
                .find(|t| !t.is_empty());
            if let Err(err) =
                session.connect(transport, bridge_addr.as_deref(), bridge_token.as_deref())
            {
                // Missing `effectcraft-cli` is not a transport failure to
                // mask with a `Subprocess` fallback: `run_effectcraft` would
                // fail identically, so surface the actionable error now.
                if matches!(
                    err,
                    CompositorDomainError::Io(ref msg) if msg.contains("not found on PATH")
                ) {
                    return Err(err);
                }
                tracing::warn!(
                    "EffectCraft {transport:?} connect failed ({err}); falling back to Subprocess"
                );
                return Ok(false);
            }
        }
        let is_fake = session.transport() == crate::EffectcraftTransport::Fake;
        // Best-effort `close()` on any mid-drive error so a failed run
        // never leaks the spawned MCP child; the success path's trailing
        // `close()` is idempotent (a second close is a no-op).
        if let Err(err) = Self::drive_session_preparation(&mut *session, self, params, is_fake) {
            let _ = session.close();
            return Err(err);
        }
        Ok(true)
    }

    /// Drive the EffectCraft pipeline over the persistent session
    /// (McpStdio / BridgeTcp): setup, import, per-layer timing, keyframes,
    /// camera, then one `save` (plan `d77e51ff` PR5 — replaces the
    /// per-call subprocess round-trips). The session was connected by
    /// `execute_preparation` before this runs.
    fn drive_session_preparation(
        session: &mut dyn ICompositorEffectcraftSessionProtocol,
        runner: &Self,
        params: SessionPreparationParams<'_>,
        is_fake: bool,
    ) -> Result<(), CompositorDomainError> {
        let ecproj_path = params.ecproj_path;
        let source_path = params.source_path;
        let fps_f64 = params.fps_f64;
        let duration_sec = params.duration_sec;
        let manifest_layers = params.manifest_layers;
        let camera_manifest_path = params.camera_manifest_path;
        let brush_manifest_path = params.brush_manifest_path;
        let drag_manifest_path = params.drag_manifest_path;
        use serde_json::{Value, json};

        // Setup: fresh project + 1080×1920 vertical comp, mirroring the
        // Subprocess `create_effectcraft_comp` step (setup.rs).
        let comp_name = format!(
            "PSD Timelapse {}",
            source_path
                .file_stem()
                .and_then(|s| s.to_str())
                .unwrap_or("untitled")
        );
        session.exec("file.newProject", json!({}))?;
        session.exec(
            "comp.new",
            session_comp_new_params(&comp_name, fps_f64, duration_sec),
        )?;
        session.exec(
            "comp.settings",
            json!({
                "comp": comp_name,
                "motionBlurSamples": 16,
                "renderer": "advanced3D",
            }),
        )?;
        session.exec(
            "comp.setSwitch",
            json!({"comp": comp_name, "switch": "motionBlur", "value": true}),
        )?;
        session.exec("comp.open", json!({"comp": comp_name}))?;

        runner.ensure_not_cancelled()?;

        // Import: PSD layers + shared overlay assets.
        let import_res = session.exec(
            "file.import",
            json!({
                "paths": [source_path.display().to_string()],
                "importAs": "compositionLayerSizes",
                "addToComp": false,
            }),
        )?;
        let comp_id = import_res
            .get("comps")
            .and_then(|v| v.as_array())
            .and_then(|a| a.first())
            .and_then(|v| v.as_u64())
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "PSD import returned no composition ID".to_owned(),
                )
            })?;
        session.exec("comp.open", json!({"comp": comp_id}))?;
        let info = session.info()?;
        let imported_comp = info.get("activeComp");
        let psd_w = imported_comp
            .and_then(|v| v.get("width"))
            .and_then(|v| v.as_f64())
            .unwrap_or(1080.0);
        let psd_h = imported_comp
            .and_then(|v| v.get("height"))
            .and_then(|v| v.as_f64())
            .unwrap_or(1920.0);
        let (fit_scale, offset_x, offset_y) =
            compute_psd_fit_transform(psd_w, psd_h, 1080.0, 1920.0);
        let psd_layer_names: Vec<String> = imported_comp
            .and_then(|v| v.get("layers"))
            .and_then(|v| v.as_array())
            .ok_or_else(|| {
                CompositorDomainError::Validation(
                    "EffectCraft import returned no activeComp.layers".to_owned(),
                )
            })?
            .iter()
            .filter_map(|layer| {
                layer
                    .get("name")
                    .and_then(|v| v.as_str())
                    .map(|n| n.split('\0').next().unwrap_or(n).to_owned())
            })
            .collect();
        let imported_item_ids: Vec<u64> = import_res
            .get("items")
            .and_then(|v| v.as_array())
            .map(|arr| arr.iter().filter_map(|v| v.as_u64()).collect())
            .unwrap_or_default();
        let project_items: Vec<Value> = info
            .get("project")
            .and_then(|v| v.get("items"))
            .and_then(|v| v.as_array())
            .cloned()
            .unwrap_or_default();

        let image_item_ids: Vec<u64> = imported_item_ids
            .iter()
            .filter_map(|item_id| {
                let is_non_image_container = project_items.iter().any(|it| {
                    it.get("id").and_then(|v| v.as_u64()) == Some(*item_id)
                        && matches!(
                            it.get("type").and_then(|v| v.as_str()),
                            Some("Composition") | Some("Folder")
                        )
                });
                if is_non_image_container {
                    None
                } else {
                    Some(*item_id)
                }
            })
            .collect();

        session.exec("comp.open", json!({"comp": 1}))?;

        // Add image items in reverse so the top-most PSD layer lands on top;
        // each added layer gets 3D + motion-blur switches, its name, and
        // its PSD-placed anchor/position/scale restored from the imported comp.
        let mut layer_mapping: std::collections::HashMap<String, u32> =
            std::collections::HashMap::new();
        let count = psd_layer_names.len().min(image_item_ids.len());
        for i in (0..count).rev() {
            let item_id = image_item_ids[i];
            let add_res = session.exec("layer.addItem", json!({"item": item_id}))?;
            let layer_id = parse_effectcraft_layer_id(&add_res).ok_or_else(|| {
                CompositorDomainError::Validation(format!(
                    "EffectCraft layer.addItem returned no layer id for item {item_id}"
                ))
            })?;
            session.exec(
                "layer.setSwitch",
                json!({"layer": layer_id, "switch": "threeD", "value": true}),
            )?;
            session.exec(
                "layer.setSwitch",
                json!({"layer": layer_id, "switch": "motionBlur", "value": true}),
            )?;
            let raw_name = &psd_layer_names[i];
            let layer_name = crate::utility_effectcraft_runner::clean_imported_layer_name(raw_name);
            session.exec(
                "layer.rename",
                json!({"layer": layer_id, "name": layer_name}),
            )?;
            layer_mapping.insert(raw_name.clone(), layer_id);
            layer_mapping.insert(layer_name.clone(), layer_id);
            let manifest_key = layer_manifest_key(raw_name);
            if !manifest_key.is_empty() {
                layer_mapping.insert(manifest_key, layer_id);
            }
            crate::utility_effectcraft_runner::bind_manifest_layer_by_name(
                &mut layer_mapping,
                manifest_layers,
                raw_name,
                &layer_name,
                layer_id,
            );
            // Restore the PSD layer's anchor/position/scale from the imported
            // composition (mirrors `set_layer_anchor_from_imported` in the
            // Subprocess importer; unresolvable ids skipped, command errors propagate).
            session.restore_layer_anchor(comp_id, i, layer_id)?;
        }
        if is_fake {
            crate::utility_effectcraft_runner::bind_fake_manifest_layer_fallback(
                &mut layer_mapping,
                manifest_layers,
            );
        }
        // Close the temporary imported PSD comp so openComps only holds main comp.
        if let Err(e) = session.exec("comp.close", json!({"comp": comp_id})) {
            tracing::warn!(
                "failed to close temporary imported PSD comp {comp_id} (non-fatal, temporary composition may remain open in .ecproj): {e}"
            );
        }
        session.exec("comp.open", json!({"comp": 1}))?;

        runner.ensure_not_cancelled()?;

        // Timeline: per-layer in/out points (revealed layers stay visible until comp end).
        for layer_value in manifest_layers {
            let layer_id = layer_value
                .get("id")
                .and_then(|v| v.as_str())
                .unwrap_or_default();
            let visible_range = layer_value.get("visible_range").and_then(|v| v.as_array());
            let start_frame = visible_range
                .and_then(|r| r.first())
                .and_then(|v| v.as_u64())
                .unwrap_or(0);
            if let Some(ec_layer_id) = layer_mapping.get(layer_id) {
                session.exec(
                    "layer.timing",
                    session_timing_params(
                        *ec_layer_id,
                        start_frame as f64 / fps_f64,
                        duration_sec,
                        duration_sec,
                    ),
                )?;
            }
        }

        runner.ensure_not_cancelled()?;

        // Keyframes: drag and brush manifests (same shapes as the
        // Subprocess keyframe capabilities).
        session_apply_drag_manifest(
            session,
            &layer_mapping,
            drag_manifest_path,
            fps_f64,
            (fit_scale, offset_x, offset_y),
        )?;
        if brush_manifest_path.is_file() {
            let brush_layers = parse_brush_manifest(brush_manifest_path)?;
            let brush_layer_vo = session.import_brush_overlay()?;
            let brush_layer_id: u32 = brush_layer_vo.value.parse().map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "invalid brush layer id '{}': {e}",
                    brush_layer_vo.value
                ))
            })?;
            for brush_layer in &brush_layers {
                if brush_layer.motion_keyframes.is_empty() && brush_layer.brush_keyframes.is_empty()
                {
                    continue;
                }
                for mk in &brush_layer.motion_keyframes {
                    let time = mk.frame as f64 / fps_f64;
                    session_apply_vec3_keyframe(
                        session,
                        brush_layer_id,
                        "transform/position",
                        time,
                        [
                            offset_x + mk.x * fit_scale,
                            offset_y + mk.y * fit_scale,
                            0.0,
                        ],
                    )?;
                }
                if brush_layer.brush_keyframes.is_empty()
                    && !brush_layer.motion_keyframes.is_empty()
                {
                    // Set a design-sized default ring scale at t=0.
                    let layer_cross = mask_reveal_config_for_layer(
                        &brush_layer.layer_id,
                        manifest_layers,
                        &brush_layer.motion_keyframes,
                        fps_f64,
                        (fit_scale, offset_x, offset_y),
                    )
                    .cross_axis_size;
                    let scale = layer_cross / BRUSH_ASSET_SIZE_PX * 100.0;
                    session_apply_vec3_keyframe(
                        session,
                        brush_layer_id,
                        "transform/scale",
                        0.0,
                        [scale, scale, 100.0],
                    )?;
                }
                for bk in &brush_layer.brush_keyframes {
                    let time = bk.frame as f64 / fps_f64;
                    // Design-scalable ring: the layer's cross-axis (perpendicular
                    // dimension in comp px) sets the base ring width; bk.size
                    // (PSD stroke size, ≈ 10–22) modulates it as a ratio around
                    // the base-10 value, so a larger design → larger brush.
                    let layer_cross = mask_reveal_config_for_layer(
                        &brush_layer.layer_id,
                        manifest_layers,
                        &brush_layer.motion_keyframes,
                        fps_f64,
                        (fit_scale, offset_x, offset_y),
                    )
                    .cross_axis_size;
                    let size_ratio = bk.size / 10.0;
                    let cross = layer_cross * size_ratio;
                    let scale = cross / BRUSH_ASSET_SIZE_PX * 100.0;
                    session_apply_vec3_keyframe(
                        session,
                        brush_layer_id,
                        "transform/scale",
                        time,
                        [scale, scale, 100.0],
                    )?;
                    session_apply_scalar_keyframe(
                        session,
                        brush_layer_id,
                        "transform/opacity",
                        time,
                        bk.opacity * 100.0,
                    )?;
                }
                if !brush_layer.motion_keyframes.is_empty() {
                    let Some(&ec_layer_id) = layer_mapping.get(&brush_layer.layer_id) else {
                        tracing::warn!(
                            "brush layer '{}' missing from layer_mapping; skipping mask reveal",
                            brush_layer.layer_id
                        );
                        continue;
                    };
                    let reveal_config = mask_reveal_config_for_layer(
                        &brush_layer.layer_id,
                        manifest_layers,
                        &brush_layer.motion_keyframes,
                        fps_f64,
                        (fit_scale, offset_x, offset_y),
                    );
                    runner.ec_mask_reveal.apply_mask_reveal_session(
                        session,
                        &ec_layer_id.to_string(),
                        &brush_layer.motion_keyframes,
                        &brush_layer.brush_keyframes,
                        &reveal_config,
                    )?;
                }
            }
        }

        runner.ensure_not_cancelled()?;

        // Camera: 3D camera + manifest keyframes.
        session_apply_camera_manifest(session, camera_manifest_path, fps_f64)?;

        // Persist once at the end (plan d77e51ff: one save, not 39).
        session.save(ecproj_path)?;
        session.close()
    }
}
