//! Dependency-aware agent over the Compositor aggregate surface.
//!
//! The agent owns only the aggregate surface (AES402 single `execute` entry
//! point). Per-stage verbs live on the injected `ICompositorProtocol`
//! capability; the EffectCraft capability seams are exposed for the System
//! job pipeline through [`CompositorDependencies`].

use std::sync::Arc;

use psd_shared::taxonomy_pipeline_state_vo::PipelineStage;

use crate::contract_compositor_aggregate::{CompositorAggregate, CompositorDependencies};
use crate::contract_compositor_protocol::ICompositorProtocol;
use crate::taxonomy_compositor_error::CompositorDomainError;
use crate::taxonomy_compositor_request::{
    CompositorOperationVO, CompositorRequestVO, ProgressCallback,
};
use crate::taxonomy_compositor_response::CompositorResponseVO;
use crate::taxonomy_compositor_vo::CompositedSceneVO;

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Plan one PSD into a run-static EffectCraft project (`.ecproj`).
pub struct CompositorOrchestrator {
    capability: Arc<dyn ICompositorProtocol>,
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
                let scene = cap.prepare_scene(
                    psd_path,
                    work_dir,
                    request.background.as_deref(),
                    request.effectcraft_transport,
                )?;
                Ok(CompositorResponseVO::new(request.operation)
                    .with_scene(scene)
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
            CompositorOperationVO::RenderFrame => {
                let ecproj_path = request.ecproj_path.as_ref().ok_or_else(|| {
                    CompositorDomainError::Validation(
                        "RENDER_FRAME requires ecproj_path, frame, and out_path".to_owned(),
                    )
                })?;
                let frame = request.frame.ok_or_else(|| {
                    CompositorDomainError::Validation(
                        "RENDER_FRAME requires ecproj_path, frame, and out_path".to_owned(),
                    )
                })?;
                let out_path = request.out_path.as_ref().ok_or_else(|| {
                    CompositorDomainError::Validation(
                        "RENDER_FRAME requires ecproj_path, frame, and out_path".to_owned(),
                    )
                })?;
                let rendered = cap.render_frame(ecproj_path, frame, out_path)?;
                Ok(CompositorResponseVO::new(request.operation).with_rendered_frame(rendered))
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
        _dependencies: &CompositorDependencies,
    ) -> Self {
        Self { capability }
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

    /// Plan the scripting and animator manifests and persist the EffectCraft project (.ecproj).
    ///
    /// # Errors
    ///
    /// Returns [`CompositorDomainError`] when preparation fails.
    pub fn prepare_scene(
        &self,
        psd_path: &std::path::Path,
        work_dir: &std::path::Path,
        background: Option<&str>,
        effectcraft_transport: Option<
            psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig,
        >,
    ) -> Result<CompositedSceneVO, CompositorDomainError> {
        self.capability
            .prepare_scene(psd_path, work_dir, background, effectcraft_transport)
    }
}
