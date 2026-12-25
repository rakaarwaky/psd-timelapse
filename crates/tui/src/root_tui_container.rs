//! `psd-tui` — Composition root for the TUI surface (AES702).
//!
//! AES201 root scope: wiring is the one place allowed to touch containers and
//! orchestrators. It builds the five feature aggregates once, hands them to
//! [`TuiDependencyAggregate`], and knows nothing about keys, tabs, or drawing.

use std::sync::Arc;

use psd_animator::{AnimatorAggregate, AnimatorContainer};
use psd_compositor::{CompositorAggregate, CompositorContainer};
use psd_job::{IJobAggregate, JobContainer};
use psd_scripting::{ScriptingAggregate, ScriptingContainer};
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use psd_workspace::{IWorkspaceAggregate, build_workspace_orchestrator};

use crate::contract_tui_dependency_aggregate::TuiDependencyAggregate;
use crate::utility_tui_environment::transport_from_env;

/// Owns the wired aggregates for one TUI launch.
pub struct TuiContainer {
    dependencies: TuiDependencyAggregate,
}

impl TuiContainer {
    /// Wire the production aggregates, seeding the transport from the environment.
    #[must_use]
    pub fn new() -> Self {
        Self::with_transport(transport_from_env())
    }

    /// Wire the production aggregates with an explicit EffectCraft transport.
    ///
    /// The compositor is wired only when its own wiring succeeds; a `None`
    /// handle is reported by the Pipeline tab as a stage failure rather than
    /// aborting the launch (the Jobs and Workspace tabs stay usable).
    #[must_use]
    pub fn with_transport(transport: EffectcraftTransportConfig) -> Self {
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
        Self {
            dependencies: TuiDependencyAggregate::new(
                job,
                scripting,
                animator,
                workspace,
                compositor,
                transport,
            ),
        }
    }

    /// Hand the wired bundle to the caller (the CLI entry point).
    #[must_use]
    pub fn dependencies(&self) -> TuiDependencyAggregate {
        self.dependencies.clone()
    }
}

impl Default for TuiContainer {
    fn default() -> Self {
        Self::new()
    }
}
