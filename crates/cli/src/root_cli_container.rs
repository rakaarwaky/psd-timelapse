//! `psd-cli` — Composition root for the CLI surface (AES702).
//!
//! AES201 root scope: the one place allowed to name containers and
//! orchestrators. Builds the feature aggregates once and hands them to
//! [`CliDependencyAggregate`]; surfaces never compose containers themselves
//! (ARCH-S1-001).

use std::sync::Arc;

use psd_animator::{AnimatorAggregate, AnimatorContainer};
use psd_compositor::{CompositorAggregate, CompositorContainer};
use psd_job::{IJobAggregate, JobContainer};
use psd_scripting::{ScriptingAggregate, ScriptingContainer};
use psd_workspace::{IWorkspaceAggregate, build_workspace_orchestrator};

use crate::contract_cli_dependency_aggregate::CliDependencyAggregate;

/// Owns the wired aggregates for one CLI invocation.
pub struct CliContainer {
    dependencies: CliDependencyAggregate,
}

impl CliContainer {
    /// Wire the production aggregates once.
    #[must_use]
    pub fn new() -> Self {
        let scripting: Arc<dyn ScriptingAggregate> =
            Arc::new(ScriptingContainer::new().into_orchestrator());
        let animator: Arc<dyn AnimatorAggregate> =
            Arc::new(AnimatorContainer::new().into_orchestrator());
        let compositor_container = CompositorContainer::new()
            .with_aggregates(Arc::clone(&scripting), Arc::clone(&animator));
        let compositor: Option<Arc<dyn CompositorAggregate>> =
            compositor_container.orchestrator().cloned();
        let job: Arc<dyn IJobAggregate> = JobContainer::new().orchestrator();
        let workspace: Arc<dyn IWorkspaceAggregate> =
            Arc::new(build_workspace_orchestrator(None, None, None));
        // Resolve the transport once (warn-and-fallback on an invalid
        // EFFECTCRAFT_TRANSPORT, mirroring the TUI launch path).
        let transport = psd_compositor::EffectcraftSession::resolve_transport(None);
        Self {
            dependencies: CliDependencyAggregate::new(
                job, scripting, animator, workspace, compositor, transport,
            ),
        }
    }

    /// Hand the wired bundle to the surface handlers.
    #[must_use]
    pub fn dependencies(&self) -> CliDependencyAggregate {
        self.dependencies.clone()
    }
}

impl Default for CliContainer {
    fn default() -> Self {
        Self::new()
    }
}
