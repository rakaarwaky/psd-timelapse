//! `psd-tui` — Dependency bundle the composition root hands to the surface.
//!
//! AES402: the surface publishes no behaviour of its own, so this file holds one
//! data-carrying aggregate: the handles the TUI is allowed to call, resolved once
//! at launch. AES201 surface scope allows `contract(aggregate)` but forbids
//! containers, capabilities, and orchestrators, so the bundle is the seam that
//! keeps `psd-tui` free of concrete wiring.
//!
//! The compositor handle is optional: the composition root only wires it when the
//! upstream scripting and animator aggregates were injected, and the Pipeline tab
//! reports the missing seam as a stage failure instead of aborting the launch.

use std::sync::Arc;

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_compositor::contract_compositor_aggregate::CompositorAggregate;
use psd_job::contract_job_aggregate::IJobAggregate;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use psd_workspace::contract_workspace_aggregate::IWorkspaceAggregate;

/// The five aggregates the TUI surface is allowed to call, plus the transport
/// the session starts with.
#[derive(Clone)]
pub struct TuiDependencyAggregate {
    job: Arc<dyn IJobAggregate>,
    scripting: Arc<dyn ScriptingAggregate>,
    animator: Arc<dyn AnimatorAggregate>,
    workspace: Arc<dyn IWorkspaceAggregate>,
    compositor: Option<Arc<dyn CompositorAggregate>>,
    transport: EffectcraftTransportConfig,
}

impl TuiDependencyAggregate {
    /// Bundle the wired aggregates for one TUI session.
    #[must_use]
    pub fn new(
        job: Arc<dyn IJobAggregate>,
        scripting: Arc<dyn ScriptingAggregate>,
        animator: Arc<dyn AnimatorAggregate>,
        workspace: Arc<dyn IWorkspaceAggregate>,
        compositor: Option<Arc<dyn CompositorAggregate>>,
        transport: EffectcraftTransportConfig,
    ) -> Self {
        Self {
            job,
            scripting,
            animator,
            workspace,
            compositor,
            transport,
        }
    }

    /// Job queue aggregate (`job list|run|render|status|cancel`).
    #[must_use]
    pub fn job(&self) -> Arc<dyn IJobAggregate> {
        Arc::clone(&self.job)
    }

    /// Scripting aggregate (PSD validation and manifest generation).
    #[must_use]
    pub fn scripting(&self) -> Arc<dyn ScriptingAggregate> {
        Arc::clone(&self.scripting)
    }

    /// Animator aggregate (motion manifest generation).
    #[must_use]
    pub fn animator(&self) -> Arc<dyn AnimatorAggregate> {
        Arc::clone(&self.animator)
    }

    /// Workspace aggregate (`.gitignore` entry and `.psd` link).
    #[must_use]
    pub fn workspace(&self) -> Arc<dyn IWorkspaceAggregate> {
        Arc::clone(&self.workspace)
    }

    /// Compositor aggregate, or `None` when the composition root could not wire it.
    #[must_use]
    pub fn compositor(&self) -> Option<Arc<dyn CompositorAggregate>> {
        self.compositor.clone()
    }

    /// EffectCraft transport the session starts with.
    #[must_use]
    pub const fn transport(&self) -> EffectcraftTransportConfig {
        self.transport
    }
}
