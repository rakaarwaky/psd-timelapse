//! `psd-cli` — Dependency bundle the composition root hands to the surfaces.
//!
//! AES402/AES406: surfaces consume aggregate handles only, never containers or
//! orchestrators (AES201 surface scope). Mirrors the TUI's
//! `TuiDependencyAggregate` so composition policy lives in one root
//! (`root_cli_container`), not scattered across surface commands (ARCH-S1-001).

use std::sync::Arc;

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_compositor::contract_compositor_aggregate::CompositorAggregate;
use psd_job::contract_job_aggregate::IJobAggregate;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_shared::taxonomy_effectcraft_transport_vo::EffectcraftTransportConfig;
use psd_workspace::contract_workspace_aggregate::IWorkspaceAggregate;

/// The feature aggregates the CLI surfaces are allowed to call, plus the
/// EffectCraft transport resolved once at the composition root.
#[derive(Clone)]
pub struct CliDependencyAggregate {
    job: Arc<dyn IJobAggregate>,
    scripting: Arc<dyn ScriptingAggregate>,
    animator: Arc<dyn AnimatorAggregate>,
    workspace: Arc<dyn IWorkspaceAggregate>,
    compositor: Option<Arc<dyn CompositorAggregate>>,
    transport: EffectcraftTransportConfig,
}

impl CliDependencyAggregate {
    /// Bundle the wired aggregates for one CLI invocation.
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

    /// Job queue aggregate (`job run|render|list|status|cancel`).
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

    /// Workspace aggregate (`.gitignore` entries and `.psd` link).
    #[must_use]
    pub fn workspace(&self) -> Arc<dyn IWorkspaceAggregate> {
        Arc::clone(&self.workspace)
    }

    /// Compositor aggregate, or `None` when the root could not wire it.
    #[must_use]
    pub fn compositor(&self) -> Option<Arc<dyn CompositorAggregate>> {
        self.compositor.clone()
    }

    /// EffectCraft transport resolved from the environment at launch
    /// (warn-and-fallback on an invalid `EFFECTCRAFT_TRANSPORT`).
    #[must_use]
    pub const fn transport(&self) -> EffectcraftTransportConfig {
        self.transport
    }
}
