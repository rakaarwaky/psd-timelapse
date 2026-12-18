//! Coordinate the Scripting-to-Animator manifest transformation.
//!
//! The agent owns the `AnimatorAggregate` surface. The read/write verbs
//! delegate to the injected `IManifestWriterProtocol` subsystem; the
//! calculate/orchestrate verbs delegate to the injected `IAnimatorProtocol`
//! capability which wires the full pipeline.
//!
//! AES405: the agent injects the subsystem protocol it dispatches to plus
//! the orchestration capability (AES405-11).

use std::sync::Arc;

use psd_scripting::ScriptingManifest;
use psd_shared::taxonomy_common_vo::FilePath;

use crate::contract_animator_aggregate::AnimatorAggregate;
use crate::contract_animator_protocol::{IAnimatorProtocol, IManifestWriterProtocol, ProgressCallback};
use crate::taxonomy_animator_error::{AnimatorDomainError, AnimatorError};
use crate::taxonomy_animator_request::{AnimatorOperationVO, AnimatorRequestVO};
use crate::taxonomy_animator_response::AnimatorResponseVO;
use crate::taxonomy_animator_vo::{AnimatorManifestVO};

// ─── Block 1: Module Declaration ────────────────────────────────────────

/// Single entry point over the Animator feature.
///
/// AES402 shape: the aggregate surface is exactly one `execute` method,
/// dispatching on the request operation. AES405-11: the agent injects the
/// subsystem protocol it dispatches to plus the orchestration capability.
pub struct AnimatorOrchestrator {
    /// Subsystem protocol — reads and writes Animator manifests.
    manifest_writer: Arc<dyn IManifestWriterProtocol>,
    /// Orchestration capability — runs timeline calculation and the full pipeline.
    capability: Arc<dyn IAnimatorProtocol>,
}

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl AnimatorAggregate for AnimatorOrchestrator {
    fn execute(
        &self,
        request: AnimatorRequestVO,
    ) -> Result<AnimatorResponseVO, AnimatorDomainError> {
        match request.operation {
            AnimatorOperationVO::ReadManifest => {
                let manifest_path = request.manifest_path.clone().ok_or_else(|| {
                    AnimatorDomainError::from(AnimatorError::new(
                        "read_manifest requires manifest_path",
                    ))
                })?;
                let read_value = self.manifest_writer.read_scripting_manifest(manifest_path)?;
                Ok(AnimatorResponseVO::new(AnimatorOperationVO::ReadManifest)
                    .with_scripting_manifest(read_value))
            }
            AnimatorOperationVO::CalculateTimeline => {
                let manifest = request.scripting_manifest.clone().ok_or_else(|| {
                    AnimatorDomainError::from(AnimatorError::new(
                        "calculate_timeline requires scripting_manifest",
                    ))
                })?;
                let timeline_value = self.calculate_timeline(&manifest)?;
                Ok(
                    AnimatorResponseVO::new(AnimatorOperationVO::CalculateTimeline)
                        .with_animator_manifest(timeline_value),
                )
            }
            AnimatorOperationVO::Orchestrate => {
                let manifest_path = request.manifest_path.clone().ok_or_else(|| {
                    AnimatorDomainError::from(AnimatorError::new(
                        "orchestrate requires manifest_path",
                    ))
                })?;
                let orch_path = self.capability.orchestrate(
                    manifest_path,
                    request.output_path.as_ref(),
                    request.psd_path.as_ref(),
                    None,
                )?;
                Ok(AnimatorResponseVO::new(AnimatorOperationVO::Orchestrate)
                    .with_manifest_path(orch_path))
            }
            AnimatorOperationVO::WriteManifest => {
                let manifest = request.animator_manifest.clone().ok_or_else(|| {
                    AnimatorDomainError::from(AnimatorError::new(
                        "write_manifest requires animator_manifest",
                    ))
                })?;
                let output_path = request.output_path.clone().ok_or_else(|| {
                    AnimatorDomainError::from(AnimatorError::new(
                        "write_manifest requires output_path",
                    ))
                })?;
                let psd_path = request.psd_path.clone();
                let manifest_path = self.manifest_writer.create_camera_manifest(
                    &manifest,
                    Some(&output_path),
                    psd_path.as_ref(),
                    None,
                )?;
                let _ = self.manifest_writer.create_brush_manifest(
                    &manifest,
                    Some(&output_path),
                    psd_path.as_ref(),
                    None,
                );
                let _ = self.manifest_writer.create_drag_manifest(
                    &manifest,
                    Some(&output_path),
                    psd_path.as_ref(),
                    None,
                );
                Ok(AnimatorResponseVO::new(AnimatorOperationVO::WriteManifest)
                    .with_manifest_path(manifest_path))
            }
        }
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl AnimatorOrchestrator {
    /// Construct an `AnimatorOrchestrator` from its injected subsystem protocols.
    #[must_use]
    pub fn new(
        manifest_writer: Arc<dyn IManifestWriterProtocol>,
        capability: Arc<dyn IAnimatorProtocol>,
    ) -> Self {
        Self {
            manifest_writer,
            capability,
        }
    }

    /// Read one typed, bounds-bearing Scripting manifest.
    pub fn read_manifest(
        &self,
        file_path: FilePath,
    ) -> Result<ScriptingManifest, AnimatorDomainError> {
        self.manifest_writer.read_scripting_manifest(file_path)
    }

    /// Generate geometry-aware keyframes while preserving layer metadata.
    pub fn calculate_timeline(
        &self,
        manifest: &ScriptingManifest,
    ) -> Result<AnimatorManifestVO, AnimatorDomainError> {
        self.calculate_timeline_with_progress(manifest, None)
    }

    /// Generate geometry-aware keyframes while reporting per-layer progress.
    pub fn calculate_timeline_with_progress(
        &self,
        manifest: &ScriptingManifest,
        progress_callback: Option<&ProgressCallback>,
    ) -> Result<AnimatorManifestVO, AnimatorDomainError> {
        self.capability.calculate_timeline(manifest, progress_callback)
    }


    /// Run read, geometry-aware calculation, and write in order.
    pub fn orchestrate(
        &self,
        manifest_path: FilePath,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
    ) -> Result<FilePath, AnimatorDomainError> {
        self.capability.orchestrate(manifest_path, output_path, psd_path, None)
    }

    /// Run read, geometry-aware calculation, and write while reporting progress.
    pub fn orchestrate_with_progress(
        &self,
        manifest_path: FilePath,
        output_path: Option<&FilePath>,
        psd_path: Option<&FilePath>,
        progress_callback: Option<&ProgressCallback>,
    ) -> Result<FilePath, AnimatorDomainError> {
        self.capability
            .orchestrate(manifest_path, output_path, psd_path, progress_callback)
    }
}