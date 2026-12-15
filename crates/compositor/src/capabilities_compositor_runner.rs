//! Compositor capability implementing the `ICompositorProtocol` seam.
//!
//! Owns the per-stage verb implementations (`prepare_scene`, `iter_frames`,
//! cancellation, progress) that the agent's `execute` dispatch arm delegates to.
//! The agent keeps only the aggregate surface (AES402 single-entry-point) and
//! injects this capability's protocol.
//!
//! §5 step 4: `PROGRESS_REPORT_INTERVAL` is imported from `taxonomy_compositor_constant`
//! and `invalidate_digest_cache()` is dispatched through `ISurfaceDigestProtocol`
//! (`contract_compositor_protocol.rs`) — zero `render` imports.

use std::path::{Path, PathBuf};
use std::sync::{Arc, Mutex};

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_animator::taxonomy_animator_vo::AnimatorRequestVO;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::taxonomy_scripting_vo::{ScriptingOperationVO, ScriptingRequestVO};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_shared::taxonomy_path_vo::{ManifestPathVO, PsdFilePathVO};
use psd_shared::taxonomy_pipeline_state_error::PipelineCancelledError;
use psd_shared::taxonomy_pipeline_state_vo::{PipelineProgress, PipelineStage, PsdToMp4Config};

use crate::contract_compositor_protocol::{
    ICompositorFrameCompositionProtocol, ICompositorProtocol, ICompositorRunPlanningProtocol,
    ICompositorSceneAssemblyProtocol, ISurfaceDigestProtocol,
};
use crate::taxonomy_compositor_constant::PROGRESS_REPORT_INTERVAL;
use crate::taxonomy_compositor_error::{
    CompositorDomainError, CompositorError, RunReservationError,
};
use crate::taxonomy_compositor_preparation_vo::{CompositorManifestsVO, CompositorRunPathsVO};
use crate::taxonomy_compositor_scene_vo::SceneFrame;
use crate::taxonomy_compositor_vo::{CompositedSceneVO, ProgressCallback};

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

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Per-stage Compositor verbs: prepare, iter, cancel, progress.
pub struct CompositorCapability {
    scripting: Arc<dyn ScriptingAggregate>,
    animator: Arc<dyn AnimatorAggregate>,
    run_planning: Arc<dyn ICompositorRunPlanningProtocol>,
    scene_assembly: Arc<dyn ICompositorSceneAssemblyProtocol>,
    frame_composition: Arc<dyn ICompositorFrameCompositionProtocol>,
    surface_digest: Arc<dyn ISurfaceDigestProtocol>,
    config: PsdToMp4Config,
    state: Mutex<CompositorRunState>,
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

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
        background: Option<&str>,
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        let _guard = self.acquire_run(true)?;
        self.execute_preparation(psd_path, work_dir, background)
    }

    fn iter_frames(
        &self,
        scene: &CompositedSceneVO,
    ) -> Result<Vec<SceneFrame>, CompositorDomainError> {
        let _guard = self.acquire_run(false)?;
        let mut frames = Vec::with_capacity(scene.total_frames as usize);
        for frame_index in 0..(scene.total_frames as usize) {
            self.ensure_not_cancelled()?;
            self.surface_digest.invalidate_digest_cache();
            let frame = self
                .frame_composition
                .build_scene_frame(scene, frame_index)?;
            frames.push(frame);
            if (frame_index + 1).is_multiple_of(PROGRESS_REPORT_INTERVAL) {
                self.emit_progress(
                    PipelineStage::Compositing,
                    (frame_index + 1) as u64,
                    u64::from(scene.total_frames),
                    "Compositing sequential frames",
                );
            }
        }
        Ok(frames)
    }

    fn build_frame(
        &self,
        scene: &CompositedSceneVO,
        frame_index: usize,
    ) -> Result<SceneFrame, CompositorDomainError> {
        self.ensure_not_cancelled()?;
        self.surface_digest.invalidate_digest_cache();
        let frame = self
            .frame_composition
            .build_scene_frame(scene, frame_index)?;
        if (frame_index + 1).is_multiple_of(PROGRESS_REPORT_INTERVAL) {
            self.emit_progress(
                PipelineStage::Compositing,
                (frame_index + 1) as u64,
                u64::from(scene.total_frames),
                "Compositing sequential frames",
            );
        }
        Ok(frame)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CompositorCapability {
    /// Construct the capability from its injected upstream aggregates and
    /// compositor subsystem protocols.
    #[must_use]
    pub fn new(
        scripting: Arc<dyn ScriptingAggregate>,
        animator: Arc<dyn AnimatorAggregate>,
        run_planning: Arc<dyn ICompositorRunPlanningProtocol>,
        scene_assembly: Arc<dyn ICompositorSceneAssemblyProtocol>,
        frame_composition: Arc<dyn ICompositorFrameCompositionProtocol>,
        surface_digest: Arc<dyn ISurfaceDigestProtocol>,
        config: PsdToMp4Config,
    ) -> Self {
        Self {
            scripting,
            animator,
            run_planning,
            scene_assembly,
            frame_composition,
            surface_digest,
            config,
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
        let cancelled = self.lock_state()?.cancel_requested;
        if !cancelled {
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

    fn guard_idle_stage(&self) -> Result<(), CompositorDomainError> {
        let stage = self.lock_state()?.stage;
        let busy = matches!(
            stage,
            PipelineStage::Validating
                | PipelineStage::Planning
                | PipelineStage::Animating
                | PipelineStage::Compositing
                | PipelineStage::Encoding
        );
        if busy {
            return Err(CompositorDomainError::Compositor(CompositorError::new(
                "Pipeline already running",
            )));
        }
        Ok(())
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
                "Unsupported PSD extension: .{suffix}. Only .psd files are supported; .psb and .pdd formats are not accepted."
            )));
        }
        Ok(resolved)
    }

    fn generate_manifests(
        &self,
        paths: &CompositorRunPathsVO,
    ) -> Result<CompositorManifestsVO, CompositorDomainError> {
        self.emit_progress(PipelineStage::Planning, 0, 0, "Building scripting manifest");

        let psd_str = paths.source_path.to_string_lossy().into_owned();
        let scripting_out = paths.scripting_manifest_path.to_string_lossy().into_owned();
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

        self.emit_progress(PipelineStage::Animating, 0, 0, "Building animator manifest");
        let animator_out = paths.animator_manifest_path.to_string_lossy().into_owned();
        let animator_req = AnimatorRequestVO::orchestrate(FilePath::new(scripting_out))
            .with_output_path(FilePath::new(animator_out))
            .with_psd_path(FilePath::new(psd_str));
        self.animator.execute(animator_req).map_err(|err| {
            CompositorDomainError::Compositor(CompositorError::new(err.to_string()))
        })?;
        self.ensure_not_cancelled()?;

        let manifests = self.run_planning.read_generated_manifests(paths)?;
        self.run_planning.archive_generated_manifests(paths)?;
        Ok(manifests)
    }

    fn execute_preparation(
        &self,
        psd_path: &Path,
        work_dir: &Path,
        background: Option<&str>,
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        self.guard_idle_stage()?;
        let source_path = Self::validate_psd_source(psd_path)?;
        let paths = self
            .run_planning
            .reserve_run_paths(&source_path, work_dir)?;
        self.emit_progress(PipelineStage::Validating, 0, 0, "Validating PSD input");
        self.ensure_not_cancelled()?;

        let manifests = self.generate_manifests(&paths)?;
        let timing = self.run_planning.validate_frame_timing(&manifests)?;
        self.emit_progress(
            PipelineStage::Compositing,
            0,
            u64::from(timing.total_frames),
            "Resolving scene layout",
        );

        let effective_config = self.config.clone();
        let layout = self
            .scene_assembly
            .resolve_layout(&paths, &manifests, &effective_config)?;
        let mut scene = self.scene_assembly.assemble_scene(
            &paths,
            &manifests,
            &timing,
            &layout,
            &effective_config,
        )?;
        if background.is_some() {
            let color = crate::utility_scene_planes::resolve_background_color(background);
            scene.background_plane = crate::utility_scene_planes::build_workspace_background_plane(
                &paths.scene_tex_dir,
                scene.output_size,
                color,
            );
        }
        Ok(scene)
    }
}
