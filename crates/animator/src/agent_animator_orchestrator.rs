//! Coordinate the Scripting-to-Animator manifest transformation.
//!
//! The agent owns the `AnimatorAggregate` surface and delegates per-stage verbs
//! to the injected `IAnimatorProtocol` capability (AES402/AES405). The
//! orchestrator also holds four distinct seam traits — read, calculate, write,
//! and orchestrate — so downstream composition roots can swap each subsystem
//! independently without touching the aggregate method.

use std::sync::Arc;

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;

use crate::contract_animator_aggregate::AnimatorAggregate;
use crate::contract_animator_protocol::{
    IAnimateBrushProtocol, IAnimatorProtocol, IDragPathGeneratorProtocol, IManifestWriterProtocol,
};
use crate::taxonomy_animator_error::{AnimatorDomainError, AnimatorError};
use crate::taxonomy_animator_vo::{
    AnimatorManifestVO, AnimatorOperationVO, AnimatorRequestVO, AnimatorResponseVO,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Single entry point over the Animator feature.
///
/// AES402 shape: the aggregate surface is exactly one `execute` method,
/// dispatching on the request operation and delegating to the injected
/// protocol seams. The agent carries four injected traits per
/// AES405-11: read/calculate/write/orchestrate protocol capabilities.
pub struct AnimatorOrchestrator {
    /// Read / calculate / orchestrate seam.
    pub capability: Arc<dyn IAnimatorProtocol>,
    /// Manifest writer seam (persistence side effect).
    pub writer: Arc<dyn IManifestWriterProtocol>,
    /// Drag path generator seam (pure geometry math).
    pub drag_generator: Arc<dyn IDragPathGeneratorProtocol>,
    /// Brush path generator seam (pure geometry math).
    pub brush_generator: Arc<dyn IAnimateBrushProtocol>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl AnimatorAggregate for AnimatorOrchestrator {
    fn execute(
        &self,
        request: AnimatorRequestVO,
    ) -> Result<AnimatorResponseVO, AnimatorDomainError> {
        let cap = &self.capability;
        match request.operation {
            AnimatorOperationVO::ReadManifest => {
                let manifest_path = request.manifest_path.clone().ok_or_else(|| {
                    AnimatorDomainError::from(AnimatorError::new(
                        "read_manifest requires manifest_path",
                    ))
                })?;
                let read_value = cap.read_manifest(manifest_path)?;
                Ok(AnimatorResponseVO::new(AnimatorOperationVO::ReadManifest)
                    .with_scripting_manifest(read_value))
            }
            AnimatorOperationVO::CalculateTimeline => {
                let manifest = request.scripting_manifest.clone().ok_or_else(|| {
                    AnimatorDomainError::from(AnimatorError::new(
                        "calculate_timeline requires scripting_manifest",
                    ))
                })?;
                let timeline_value = cap.calculate_timeline(&manifest, None)?;
                Ok(
                    AnimatorResponseVO::new(AnimatorOperationVO::CalculateTimeline)
                        .with_animator_manifest(timeline_value),
                )
            }
            AnimatorOperationVO::WriteManifest => {
                let animator_manifest = request.animator_manifest.clone().ok_or_else(|| {
                    AnimatorDomainError::from(AnimatorError::new(
                        "write_manifest requires animator_manifest",
                    ))
                })?;
                let write_path = cap.write_manifest(
                    &animator_manifest,
                    request.output_path.as_ref(),
                    request.psd_path.as_ref(),
                )?;
                Ok(AnimatorResponseVO::new(AnimatorOperationVO::WriteManifest)
                    .with_manifest_path(write_path))
            }
            AnimatorOperationVO::Orchestrate => {
                let manifest_path = request.manifest_path.clone().ok_or_else(|| {
                    AnimatorDomainError::from(AnimatorError::new(
                        "orchestrate requires manifest_path",
                    ))
                })?;
                let orch_path = cap.orchestrate(
                    manifest_path,
                    request.output_path.as_ref(),
                    request.psd_path.as_ref(),
                    None,
                )?;
                Ok(AnimatorResponseVO::new(AnimatorOperationVO::Orchestrate)
                    .with_manifest_path(orch_path))
            }
        }
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl AnimatorOrchestrator {
    /// Construct an `AnimatorOrchestrator` from all four injected protocol seams.
    #[must_use]
    pub fn new(
        capability: Arc<dyn IAnimatorProtocol>,
        writer: Arc<dyn IManifestWriterProtocol>,
        drag_generator: Arc<dyn IDragPathGeneratorProtocol>,
        brush_generator: Arc<dyn IAnimateBrushProtocol>,
    ) -> Self {
        Self {
            capability,
            writer,
            drag_generator,
            brush_generator,
        }
    }

    /// Read one typed, bounds-bearing Scripting manifest.
    pub fn read_manifest(
        &self,
        file_path: FilePath,
    ) -> Result<ScriptingManifest, AnimatorDomainError> {
        self.capability.read_manifest(file_path)
    }

    /// Generate geometry-aware keyframes while preserving layer metadata.
    pub fn calculate_timeline(
        &self,
        manifest: &ScriptingManifest,
    ) -> Result<AnimatorManifestVO, AnimatorDomainError> {
        self.capability.calculate_timeline(manifest, None)
    }

    /// Write one generated Animator manifest.
    pub fn write_manifest(
        &self,
        animator_manifest: &AnimatorManifestVO,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
    ) -> Result<FilePath, AnimatorDomainError> {
        self.capability
            .write_manifest(animator_manifest, output_path, psd_path)
    }

    /// Run read, geometry-aware calculation, and write in order.
    pub fn orchestrate(
        &self,
        manifest_path: FilePath,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
    ) -> Result<FilePath, AnimatorDomainError> {
        self.capability
            .orchestrate(manifest_path, output_path, psd_path, None)
    }
}
