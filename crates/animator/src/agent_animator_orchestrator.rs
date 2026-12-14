//! Coordinate the Scripting-to-Animator manifest transformation.
//!
//! The agent owns the `AnimatorAggregate` surface and delegates per-stage verbs
//! to the injected `IAnimatorProtocol` capability (AES402/AES405). It holds a
//! single public `capability` seam, matching the Python orchestrator
//! (`modules/animator/src/agent_animator_orchestrator.py` holds only
//! `_capability`). Downstream composition roots swap the capability's
//! subsystems by constructing the capability from custom protocols (see
//! `build_animator_orchestrator`), not through this agent.

use std::sync::Arc;

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;

use crate::contract_animator_aggregate::AnimatorAggregate;
use crate::contract_animator_protocol::IAnimatorProtocol;
use crate::taxonomy_animator_error::{AnimatorDomainError, AnimatorError};
use crate::taxonomy_animator_vo::{
    AnimatorManifestVO, AnimatorOperationVO, AnimatorRequestVO, AnimatorResponseVO,
};

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Single entry point over the Animator feature.
///
/// AES402 shape: the aggregate surface is exactly one `execute` method,
/// dispatching on the request operation and delegating to the injected
/// protocol capability. AES405-11: the agent keeps a single subsystem
/// capability (matching Python's `_capability`); custom protocols are wired
/// into the capability, not duplicated here as storage-only fields.
pub struct AnimatorOrchestrator {
    /// Read / calculate / orchestrate seam.
    pub capability: Arc<dyn IAnimatorProtocol>,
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
    /// Construct an `AnimatorOrchestrator` from the single injected capability protocol.
    #[must_use]
    pub fn new(capability: Arc<dyn IAnimatorProtocol>) -> Self {
        Self { capability }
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

    /// Generate geometry-aware keyframes while reporting per-layer progress.
    pub fn calculate_timeline_with_progress(
        &self,
        manifest: &ScriptingManifest,
        progress_callback: Option<&crate::contract_animator_protocol::ProgressCallback>,
    ) -> Result<AnimatorManifestVO, AnimatorDomainError> {
        self.capability
            .calculate_timeline(manifest, progress_callback)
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

    /// Run read, geometry-aware calculation, and write while reporting progress.
    pub fn orchestrate_with_progress(
        &self,
        manifest_path: FilePath,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        progress_callback: Option<&crate::contract_animator_protocol::ProgressCallback>,
    ) -> Result<FilePath, AnimatorDomainError> {
        self.capability
            .orchestrate(manifest_path, output_path, psd_path, progress_callback)
    }
}
