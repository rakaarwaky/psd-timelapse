//! Compositor capability implementing the `ICompositorProtocol` seam.
//!
//! Drives the full EffectCraft pipeline: reserve a run, build scripting and
//! animator manifests, create the EffectCraft project, import PSD layers,
//! apply timeline and keyframe edits, and hand the `.ecproj` back to the
//! renderer.
//!
//! AES402: the agent keeps only the aggregate surface; this capability owns
//! the per-stage verbs (`prepare_scene`, `iter_frames`, `cancel`).
//!
//! AES201 #8: no direct capability-to-capability imports; all injected
//! subsystems are held as `Arc<dyn Protocol>`.

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_animator::taxonomy_animator_vo::AnimatorRequestVO;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::taxonomy_scripting_vo::{ScriptingOperationVO, ScriptingRequestVO};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use psd_shared::taxonomy_pipeline_state_error::PipelineCancelledError;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage};

use crate::contract_compositor_protocol::{
    ICompositorEffectcraftBrushKeyframeProtocol, ICompositorEffectcraftCameraProtocol,
    ICompositorEffectcraftDragKeyframeProtocol, ICompositorEffectcraftImporterProtocol,
    ICompositorEffectcraftKeyframeProtocol, ICompositorEffectcraftSetupProtocol,
    ICompositorEffectcraftTimelineProtocol, ICompositorProtocol,
};
use crate::taxonomy_compositor_error::{CompositorDomainError, CompositorError, RunReservationError};
use crate::taxonomy_compositor_preparation_vo::ProgressCallback;
use crate::taxonomy_compositor_scene_vo::{CameraState, SceneFrame, SceneLayer};
use crate::taxonomy_compositor_vo::CompositedSceneVO;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

#[derive(Default)]
struct CompositorRunState {
    active: bool,
    cancel_requested: bool,
    stage: PipelineStage,
    progress_callback: Option<ProgressCallback>,
}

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
    ec_keyframe: Arc<dyn ICompositorEffectcraftKeyframeProtocol>,
    ec_camera: Arc<dyn ICompositorEffectcraftCameraProtocol>,
    ec_brush: Arc<dyn ICompositorEffectcraftBrushKeyframeProtocol>,
    ec_drag: Arc<dyn ICompositorEffectcraftDragKeyframeProtocol>,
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
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        let _guard = self.acquire_run(true)?;
        self.execute_preparation(psd_path, work_dir)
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
            frames.push(self.build_scene_frame(scene, frame_index));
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
        Ok(self.build_scene_frame(scene, frame_index))
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CompositorCapability {
    /// Construct the capability from its injected upstream aggregates and
    /// EffectCraft subsystem protocols.
    #[must_use]
    pub fn new(
        scripting: Arc<dyn ScriptingAggregate>,
        animator: Arc<dyn AnimatorAggregate>,
        ec_setup: Arc<dyn ICompositorEffectcraftSetupProtocol>,
        ec_importer: Arc<dyn ICompositorEffectcraftImporterProtocol>,
        ec_timeline: Arc<dyn ICompositorEffectcraftTimelineProtocol>,
        ec_keyframe: Arc<dyn ICompositorEffectcraftKeyframeProtocol>,
        ec_camera: Arc<dyn ICompositorEffectcraftCameraProtocol>,
        ec_brush: Arc<dyn ICompositorEffectcraftBrushKeyframeProtocol>,
        ec_drag: Arc<dyn ICompositorEffectcraftDragKeyframeProtocol>,
    ) -> Self {
        Self {
            scripting,
            animator,
            ec_setup,
            ec_importer,
            ec_timeline,
            ec_keyframe,
            ec_camera,
            ec_brush,
            ec_drag,
            state: Mutex::new(CompositorRunState::default()),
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

    fn acquire_run(
        &self,
        new_run: bool,
    ) -> Result<RunReservationGuard<'_>, CompositorDomainError> {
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
            let suffix = resolved
                .extension()
                .and_then(|s| s.to_str())
                .unwrap_or("");
            return Err(CompositorDomainError::Validation(format!(
                "Unsupported PSD extension: .{suffix}. Only .psd files are supported."
            )));
        }
        Ok(resolved)
    }

    fn build_scene_frame(&self, scene: &CompositedSceneVO, frame_index: usize) -> SceneFrame {
        SceneFrame {
            layers: vec![],
            camera: CameraState::canonical(),
            output_size: scene.output_size,
            frame_index: frame_index as u32,
        }
    }

    fn execute_preparation(
        &self,
        psd_path: &Path,
        work_dir: &Path,
    ) -> Result<CompositorDomainError::Output, CompositorDomainError> {
        // 1. Validate PSD source.
        let source_path = Self::validate_psd_source(psd_path)?;

        // 2. Create work directory structure.
        let manifest_dir = work_dir.join("manifest");
        let ecproj_path = work_dir.join("psd-timelapse.ecproj");
        std::fs::create_dir_all(&manifest_dir).map_err(|e| {
            CompositorDomainError::Io(format!(
                "failed to create manifest directory '{}': {e}",
                manifest_dir.display()
            ))
        })?;

        let scripting_manifest_path = manifest_dir.join("scripting-manifest.json");
        let animator_manifest_path = manifest_dir.join("animator-manifest.json");
        let camera_manifest_path = manifest_dir.join("camera-manifest.json");
        let brush_manifest_path = manifest_dir.join("brush-manifest.json");
        let drag_manifest_path = manifest_dir.join("drag-manifest.json");

        // 3. Build scripting manifest.
        self.emit_progress(
            PipelineStage::Planning,
            0,
            0,
            "Building scripting manifest",
        );
        let psd_str = source_path.to_string_lossy().into_owned();
        let scripting_out = scripting_manifest_path.to_string_lossy().into_owned();
        let scripting_req = ScriptingRequestVO {
            operation: ScriptingOperationVO::Orchestrate,
            psd_path: Some(PsdFilePathVO::new(psd_str.clone())),
            output_path: Some(ManifestPathVO::new(scripting_out.clone())),
            ..ScriptingRequestVO::default()
        };
        let scripting_resp = self
            .scripting
            .execute(scripting_req)
            .map_err(|err| CompositorDomainError::Compositor(CompositorError::new(err.to_string())))?;
        self.ensure_not_cancelled()?;

        // 4. Build animator manifest.
        self.emit_progress(
            PipelineStage::Animating,
            0,
            0,
            "Building animator manifest",
        );
        let animator_out = animator_manifest_path.to_string_lossy().into_owned();
        let animator_req = AnimatorRequestVO::orchestrate(FilePath::new(scripting_out))
            .with_output_path(FilePath::new(animator_out.clone()))
            .with_psd_path(FilePath::new(psd_str.clone()));
        self.animator
            .execute(animator_req)
            .map_err(|err| CompositorDomainError::Compositor(CompositorError::new(err.to_string())))?;
        self.ensure_not_cancelled()?;

        // 5. Read scripting manifest for fps and layer count.
        let scripting_json: serde_json::Value =
            serde_json::from_str(
                &std::fs::read_to_string(&scripting_manifest_path).map_err(|e| {
                    CompositorDomainError::Io(format!(
                        "failed to read scripting manifest '{}': {e}",
                        scripting_manifest_path.display()
                    ))
                })?,
            )
            .map_err(|e| {
                CompositorDomainError::Validation(format!(
                    "invalid scripting manifest JSON: {e}"
                ))
            })?;
        let fps = scripting_json
            .get("fps")
            .and_then(|v| v.as_f64())
            .unwrap_or(30.0);
        let total_frames = scripting_json
            .get("total_frames")
            .and_then(|v| v.as_u64())
            .unwrap_or(1);
        let duration_sec = total_frames as f64 / fps.max(1.0);
        let layers = scripting_json
            .get("layers")
            .and_then(|v| v.as_array())
            .cloned()
            .unwrap_or_default();

        // 6. Create EffectCraft project and composition.
        self.emit_progress(
            PipelineStage::Compositing,
            0,
            0,
            "Creating EffectCraft project",
        );
        self.ec_setup.create_effectcraft_comp(
            &ecproj_path,
            fps as u32,
            duration_sec,
            &source_path,
        )?;
        self.ensure_not_cancelled()?;

        // 7. Import PSD layers into the composition.
        self.emit_progress(
            PipelineStage::Compositing,
            1,
            total_frames as u64,
            "Importing PSD layers",
        );
        let layer_mapping =
            self.ec_importer.import_psd_layers(&ecproj_path, &source_path)?;
        self.ensure_not_cancelled()?;

        // 8. Apply per-layer timeline (in/out points).
        let fps_f64 = fps.max(1.0);
        for layer_value in &layers {
            let layer_id = layer_value
                .get("id")
                .and_then(|v| v.as_str())
                .unwrap_or("unknown");
            let visible_range = layer_value
                .get("visible_range")
                .and_then(|v| v.as_array());
            let start_frame = visible_range
                .and_then(|r| r.first())
                .and_then(|v| v.as_u64())
                .unwrap_or(0);
            let end_frame = visible_range
                .and_then(|r| r.get(1))
                .and_then(|v| v.as_u64())
                .unwrap_or(total_frames - 1);
            let start_sec = start_frame as f64 / fps_f64;
            let end_sec = (end_frame + 1) as f64 / fps_f64;
            if let Some(ec_layer_id) = layer_mapping.get(layer_id) {
                self.ec_timeline.apply_timeline(
                    &ecproj_path,
                    &ec_layer_id.to_string(),
                    start_sec,
                    end_sec,
                    duration_sec,
                )?;
            }
        }
        self.ensure_not_cancelled()?;

        // 9. Apply drag keyframes (cursor overlay).
        if drag_manifest_path.is_file() {
            let _ = self.ec_drag.apply_drag_keyframes(
                &ecproj_path,
                self.ec_keyframe.as_ref() as &dyn crate::contract_compositor_protocol::ICompositorEffectcraftKeyframeProtocol,
                &layer_mapping,
                &drag_manifest_path,
                fps_f64,
            );
        }

        // 10. Apply brush keyframes (brush overlay).
        if brush_manifest_path.is_file() {
            let _ = self.ec_brush.apply_brush_keyframes(
                &ecproj_path,
                self.ec_keyframe.as_ref() as &dyn crate::contract_compositor_protocol::ICompositorEffectcraftKeyframeProtocol,
                self.ec_importer.as_ref() as &dyn crate::contract_compositor_protocol::ICompositorEffectcraftImporterProtocol,
                &brush_manifest_path,
                fps_f64,
            );
        }

        // 11. Create camera and apply camera keyframes.
        if camera_manifest_path.is_file() {
            let camera_id = self.ec_camera.add_camera(&ecproj_path)?;
            let _ = self.ec_camera.apply_camera_keyframes_from_manifest(
                &ecproj_path,
                camera_id,
                &camera_manifest_path,
                fps_f64,
            );
        }

        self.ensure_not_cancelled()?;

        // 12. Build and return the CompositedSceneVO.
        let scene = CompositedSceneVO {
            source_path,
            scripting_manifest_path,
            animator_manifest_path,
            total_frames: total_frames as u32,
            fps: fps_f64 as f32,
            output_size: (1080, 1920),
            scene_tex_dir: manifest_dir.clone(),
            manifest_layers: layers,
            animator_layers: std::collections::HashMap::new(),
            layer_images: std::collections::HashMap::new(),
            canvas_size: (1080, 1920),
            scene_origin: (0, 0),
            design_mockup_layers: vec![],
            background_plane: SceneLayer::default(),
            canvas_plane: SceneLayer::default(),
            runtime_document_rect: (0, 0, 1080, 1920),
            doc_canvas_rect: crate::taxonomy_compositor_vo::CanvasRect::new(0.0, 0.0, 1080.0, 1920.0),
            screen_transform: crate::taxonomy_compositor_vo::ScreenSpaceTransform::default(),
            camera_distance: 1.0,
            scene_fit_scale: 1.0,
            ui_scale: 1.0,
        };
        scene.validate().map_err(|msg| {
            CompositorDomainError::Validation(msg)
        })?;
        Ok(scene)
    }
}