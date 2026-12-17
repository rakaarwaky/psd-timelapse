//! Dependency-aware agent over the Compositor aggregate surface.
//!
//! The agent owns only the aggregate surface (AES402 single `execute` entry
//! point). Per-stage verbs live on the injected `ICompositorProtocol`
//! capability; the EffectCraft capability seams are exposed for the System
//! job pipeline through [`CompositorDependencies`].

use std::sync::Arc;

use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;

use crate::contract_compositor_aggregate::{CompositorAggregate, CompositorDependencies};
use crate::contract_compositor_protocol::{
    ICompositorEffectcraftCameraProtocol, ICompositorEffectcraftImporterProtocol,
    ICompositorEffectcraftKeyframeProtocol, ICompositorEffectcraftSetupProtocol,
    ICompositorEffectcraftTimelineProtocol, ICompositorProtocol,
};
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_scene_vo::SceneFrame;
use crate::taxonomy_compositor_vo::{
    CompositedSceneVO, CompositorOperationVO, CompositorRequestVO, CompositorResponseVO,
    ProgressCallback,
};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Plan one PSD into a scene description and stream its frame descriptors.
pub struct CompositorOrchestrator {
    capability: Arc<dyn ICompositorProtocol>,
    effectcraft_setup: Arc<dyn ICompositorEffectcraftSetupProtocol>,
    effectcraft_importer: Arc<dyn ICompositorEffectcraftImporterProtocol>,
    effectcraft_timeline: Arc<dyn ICompositorEffectcraftTimelineProtocol>,
    effectcraft_keyframe: Arc<dyn ICompositorEffectcraftKeyframeProtocol>,
    effectcraft_camera: Arc<dyn ICompositorEffectcraftCameraProtocol>,
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl CompositorAggregate for CompositorOrchestrator {
    fn execute(
        &self,
        request: CompositorRequestVO,
    ) -> Result<CompositorResponseVO, CompositorDomainError> {
        let cap = &self.capability;
        match request.operation {
            CompositorOperationVO::PrepareScene => {
                let psd_path = request.psd_path.as_ref().ok_or_else(|| {
                    CompositorDomainError::Validation(
                        "PREPARE_SCENE requires psd_path and work_dir on the request".to_owned(),
                    )
                })?;
                let work_dir = request.work_dir.as_ref().ok_or_else(|| {
                    CompositorDomainError::Validation(
                        "PREPARE_SCENE requires psd_path and work_dir on the request".to_owned(),
                    )
                })?;
                let scene = cap.prepare_scene(psd_path, work_dir, request.background.as_deref())?;
                Ok(CompositorResponseVO::new(request.operation)
                    .with_scene(scene)
                    .with_stage(cap.stage()))
            }
            CompositorOperationVO::IterFrames => {
                let scene = request.scene.as_ref().ok_or_else(|| {
                    CompositorDomainError::Validation(
                        "ITER_FRAMES requires a prepared scene".to_owned(),
                    )
                })?;
                let frames = cap.iter_frames(scene)?;
                Ok(CompositorResponseVO::new(request.operation)
                    .with_frames(frames)
                    .with_stage(cap.stage()))
            }
            CompositorOperationVO::BuildFrame => {
                let scene = request
                    .shared_scene
                    .as_deref()
                    .or(request.scene.as_ref())
                    .ok_or_else(|| {
                        CompositorDomainError::Validation(
                            "BUILD_FRAME requires a prepared scene".to_owned(),
                        )
                    })?;
                let frame_index = request.frame_index.ok_or_else(|| {
                    CompositorDomainError::Validation(
                        "BUILD_FRAME requires frame_index on the request".to_owned(),
                    )
                })?;
                let frame = cap.build_frame(scene, frame_index)?;
                Ok(CompositorResponseVO::new(request.operation)
                    .with_frame(frame)
                    .with_stage(cap.stage()))
            }
            CompositorOperationVO::SetProgressCallback => {
                let callback = request.progress_callback.as_ref().ok_or_else(|| {
                    CompositorDomainError::Validation(
                        "SET_PROGRESS_CALLBACK requires progress_callback on the request"
                            .to_owned(),
                    )
                })?;
                cap.set_progress_callback(callback.clone());
                Ok(CompositorResponseVO::new(request.operation).with_stage(cap.stage()))
            }
            CompositorOperationVO::Cancel => {
                cap.cancel();
                Ok(CompositorResponseVO::new(request.operation).with_stage(cap.stage()))
            }
            CompositorOperationVO::GetActive => Ok(CompositorResponseVO::new(request.operation)
                .with_active(cap.active())
                .with_stage(cap.stage())),
            CompositorOperationVO::GetStage => {
                Ok(CompositorResponseVO::new(request.operation).with_stage(cap.stage()))
            }
        }
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl CompositorOrchestrator {
    /// Construct the orchestrator from the injected capability seam and
    /// [`CompositorDependencies`] bundle.
    #[must_use]
    pub fn new(
        capability: Arc<dyn ICompositorProtocol>,
        dependencies: &CompositorDependencies,
    ) -> Self {
        Self {
            capability,
            effectcraft_setup: Arc::clone(&dependencies.effectcraft_setup),
            effectcraft_importer: Arc::clone(&dependencies.effectcraft_importer),
            effectcraft_timeline: Arc::clone(&dependencies.effectcraft_timeline),
            effectcraft_keyframe: Arc::clone(&dependencies.effectcraft_keyframe),
            effectcraft_camera: Arc::clone(&dependencies.effectcraft_camera),
        }
    }

    /// Return whether the pipeline currently processes a video.
    #[must_use]
    pub fn active(&self) -> bool {
        self.capability.active()
    }

    /// Return the current pipeline stage.
    #[must_use]
    pub fn stage(&self) -> PipelineStage {
        self.capability.stage()
    }

    /// Register the progress callback for pipeline stage events.
    pub fn set_progress_callback(&self, callback: ProgressCallback) {
        self.capability.set_progress_callback(callback);
    }

    /// Request cancellation at the next safe sequential boundary.
    pub fn cancel(&self) {
        self.capability.cancel();
    }

    /// Plan manifests and resolve the run-static scene description.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when preparation fails.
    pub fn prepare_scene(
        &self,
        psd_path: &std::path::Path,
        work_dir: &std::path::Path,
        background: Option<&str>,
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        self.capability
            .prepare_scene(psd_path, work_dir, background)
    }

    /// Yield immutable frame descriptors on demand in monotonic order.
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when frame iteration fails or is cancelled.
    pub fn iter_frames(
        &self,
        scene: &CompositedSceneVO,
    ) -> Result<Vec<SceneFrame>, CompositorDomainError> {
        self.capability.iter_frames(scene)
    }

    /// Return the EffectCraft setup capability.
    #[must_use]
    pub fn effectcraft_setup(&self) -> &Arc<dyn ICompositorEffectcraftSetupProtocol> {
        &self.effectcraft_setup
    }

    /// Return the EffectCraft importer capability.
    #[must_use]
    pub fn effectcraft_importer(&self) -> &Arc<dyn ICompositorEffectcraftImporterProtocol> {
        &self.effectcraft_importer
    }

    /// Return the EffectCraft timeline capability.
    #[must_use]
    pub fn effectcraft_timeline(&self) -> &Arc<dyn ICompositorEffectcraftTimelineProtocol> {
        &self.effectcraft_timeline
    }

    /// Return the EffectCraft keyframe capability.
    #[must_use]
    pub fn effectcraft_keyframe(&self) -> &Arc<dyn ICompositorEffectcraftKeyframeProtocol> {
        &self.effectcraft_keyframe
    }

    /// Return the EffectCraft camera capability.
    #[must_use]
    pub fn effectcraft_camera(&self) -> &Arc<dyn ICompositorEffectcraftCameraProtocol> {
        &self.effectcraft_camera
    }
}
