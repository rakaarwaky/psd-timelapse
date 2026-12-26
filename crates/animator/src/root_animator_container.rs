//! Dependency wiring for the Animator main stream (AES702).
//!
//! Wires `AnimatorOrchestrator` + `AnimatorCapability` + `BrushPathAnimator` +
//! `DragPathAnimator` + `ManifestWriter` + `CapabilitiesCameraProjection`
//! (matching `modules/animator/src/root_animator_container.py`).

use std::sync::Arc;

use crate::agent_animator_orchestrator::AnimatorOrchestrator;
use crate::capabilities_animator_camera_projection::CapabilitiesCameraProjection;
use crate::capabilities_animator_runner::AnimatorCapability;
use crate::capabilities_brush_path::BrushPathAnimator;
use crate::capabilities_drag_path::DragPathAnimator;
use crate::capabilities_manifest_writer::ManifestWriter;
use crate::contract_animator_protocol::{
    IAnimateBrushProtocol, IAnimatorProtocol, ICameraProjectionProtocol,
    IDragPathGeneratorProtocol, IManifestWriterProtocol,
};

/// Build and validate the Animator dependency graph.
#[must_use]
pub fn build_animator_orchestrator(
    manifest_writer: Option<Arc<dyn IManifestWriterProtocol>>,
    drag_animator: Option<Arc<dyn IDragPathGeneratorProtocol>>,
    brush_animator: Option<Arc<dyn IAnimateBrushProtocol>>,
    camera_projection: Option<Arc<dyn ICameraProjectionProtocol>>,
) -> AnimatorOrchestrator {
    let resolved_writer = manifest_writer.unwrap_or_else(|| Arc::new(ManifestWriter::new()));
    let resolved_drag = drag_animator.unwrap_or_else(|| Arc::new(DragPathAnimator::new()));
    let resolved_brush = brush_animator.unwrap_or_else(|| Arc::new(BrushPathAnimator::new()));
    let resolved_camera =
        camera_projection.unwrap_or_else(|| Arc::new(CapabilitiesCameraProjection));
    let capability: Arc<dyn IAnimatorProtocol> = Arc::new(AnimatorCapability::new(
        resolved_writer.clone(),
        resolved_drag.clone(),
        resolved_brush.clone(),
        resolved_camera.clone(),
    ));
    AnimatorOrchestrator::new(resolved_writer, capability)
}

/// Own the concrete dependencies for the Animator main stream.
pub struct AnimatorContainer {
    orchestrator: AnimatorOrchestrator,
}

impl AnimatorContainer {
    /// Wire the default production Animator capabilities into one `AnimatorOrchestrator`.
    #[must_use]
    pub fn new() -> Self {
        Self {
            orchestrator: build_animator_orchestrator(None, None, None, None),
        }
    }

    /// Return the wired `AnimatorOrchestrator` agent.
    #[must_use]
    pub fn orchestrator(&self) -> &AnimatorOrchestrator {
        &self.orchestrator
    }

    /// Take ownership of the wired `AnimatorOrchestrator` (for composition roots
    /// that inject it into another feature's aggregate seam).
    #[must_use]
    pub fn into_orchestrator(self) -> AnimatorOrchestrator {
        self.orchestrator
    }
}

impl Default for AnimatorContainer {
    fn default() -> Self {
        Self::new()
    }
}
