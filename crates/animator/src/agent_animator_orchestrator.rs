//! Coordinate the Scripting-to-Animator manifest transformation.
//!
//! The agent owns the `AnimatorAggregate` surface. The read verb delegates to
//! the injected `IManifestWriterProtocol` subsystem; the calculate/orchestrate
//! verbs delegate to the injected `IAnimatorProtocol` capability which wires
//! the full pipeline. `execute` is the only entry point — callers pass an
//! `AnimatorRequestVO` instead of calling per-verb methods (same shape as the
//! scripting orchestrator).
//!
//! AES405: the agent injects the subsystem protocol it dispatches to plus
//! the orchestration capability (AES405-11).

use std::sync::Arc;

use crate::contract_animator_aggregate::AnimatorAggregate;
use crate::contract_animator_protocol::{IAnimatorProtocol, IManifestWriterProtocol};
use crate::taxonomy_animator_error::{AnimatorDomainError, AnimatorError};
use crate::taxonomy_animator_request::{AnimatorOperationVO, AnimatorRequestVO};
use crate::taxonomy_animator_response::AnimatorResponseVO;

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
                    AnimatorDomainError::from(AnimatorError::missing_field(
                        "read_manifest",
                        "manifest_path",
                    ))
                })?;
                let read_value = self
                    .manifest_writer
                    .read_scripting_manifest(manifest_path)?;
                Ok(AnimatorResponseVO::new(AnimatorOperationVO::ReadManifest)
                    .with_scripting_manifest(read_value))
            }
            AnimatorOperationVO::CalculateTimeline => {
                let manifest = request.scripting_manifest.clone().ok_or_else(|| {
                    AnimatorDomainError::from(AnimatorError::missing_field(
                        "calculate_timeline",
                        "scripting_manifest",
                    ))
                })?;
                let build = self
                    .capability
                    .calculate_timeline(&manifest, request.progress_callback.as_ref())?;
                Ok(
                    AnimatorResponseVO::new(AnimatorOperationVO::CalculateTimeline)
                        .with_animator_manifest(build.manifest),
                )
            }
            AnimatorOperationVO::Orchestrate => {
                let manifest_path = request.manifest_path.clone().ok_or_else(|| {
                    AnimatorDomainError::from(AnimatorError::missing_field(
                        "orchestrate",
                        "manifest_path",
                    ))
                })?;
                let orch_path = self.capability.orchestrate(
                    manifest_path,
                    request.output_path.as_ref(),
                    request.psd_path.as_ref(),
                    request.progress_callback.as_ref(),
                )?;
                Ok(AnimatorResponseVO::new(AnimatorOperationVO::Orchestrate)
                    .with_manifest_path(orch_path))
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
}
