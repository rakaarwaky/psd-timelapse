//! Composition root for the PSD Timelapse CLI surface (AES702).
//!
//! Wires `SystemContainer`, `ScriptingContainer`, `AnimatorContainer`, and
//! `DebugContainer` into the L3 CLI surface commands (`SystemCommand`,
//! `ScriptingCommand`, `AnimatorCommand`, `DebugCommand`, `DiagnosticsCommand`,
//! and `InteractiveStudio`).

use std::sync::{Arc, Mutex};

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_animator::root_animator_container::build_animator_orchestrator;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::root_scripting_container::ScriptingContainer;
use psd_scripting::{ScriptingError, ScriptingRequestVO, ScriptingResponseVO};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::root_system_container::{SystemContainer, SystemContainerOverrides};
use psd_system::taxonomy_system_error::SystemDomainError;
use psd_system::taxonomy_system_request_vo::SystemRequestVO;

use crate::surface_cli_animator_command::AnimatorCommand;
use crate::surface_cli_diagnostics_command::DiagnosticsCommand;
use crate::surface_cli_interactive_command::{InteractiveStudio, SystemCommandFactory};
use crate::surface_cli_scripting_command::ScriptingCommand;
use crate::surface_cli_system_command::SystemCommand;
use crate::taxonomy_cli_error::CliError;

/// Forwards the scripting container's orchestrator as a `ScriptingAggregate`.
/// Renamed from `ScriptingContainerAggregate` to avoid implying this *is* the container.
struct ScriptingOrchestratorAggregate(ScriptingContainer);

impl ScriptingAggregate for ScriptingOrchestratorAggregate {
    fn execute(&self, request: ScriptingRequestVO) -> Result<ScriptingResponseVO, ScriptingError> {
        self.0.orchestrator().execute(request)
    }
}

pub(crate) fn lock_unpoisoned<T>(mutex: &Mutex<T>) -> std::sync::MutexGuard<'_, T> {
    mutex.lock().unwrap_or_else(|e| e.into_inner())
}

/// Composition root owning CLI surface command wiring and active-render tracking.
pub struct CliContainer {
    // Shared with the studio factory closure, so Interior-mutability is
    // required; `Vec` so cancel-on-shutdown can address every aggregate
    // ever built, not just the most recently created one (#18).
    active_systems: Arc<Mutex<Vec<Arc<dyn ISystemAggregate>>>>,
}

impl Default for CliContainer {
    fn default() -> Self {
        Self::new()
    }
}

impl CliContainer {
    /// Construct a new `CliContainer`.
    #[must_use]
    pub fn new() -> Self {
        Self {
            active_systems: Arc::new(Mutex::new(Vec::new())),
        }
    }

    /// Build and track one `SystemContainer` aggregate (validated config).
    ///
    /// # Errors
    ///
    /// Returns [`CliError::Usage`] when configuration loading fails.
    fn build_and_track(
        active_systems: &Mutex<Vec<Arc<dyn ISystemAggregate>>>,
        config_path: Option<FilePath>,
        raster_backend: Option<String>,
    ) -> Result<Arc<dyn ISystemAggregate>, CliError> {
        let container = SystemContainer::new(SystemContainerOverrides {
            config_path,
            raster_backend,
            ..SystemContainerOverrides::default()
        });
        container
            .configuration
            .load()
            .map_err(|err| CliError::Usage(err.to_string()))?;
        let agg = container.aggregate();
        let mut guard = lock_unpoisoned(active_systems);
        guard.push(Arc::clone(&agg));
        Ok(agg)
    }

    /// Compose a `SystemContainer`, validating configuration and tracking active runs.
    ///
    /// # Errors
    ///
    /// Returns [`CliError::Usage`] when configuration loading fails.
    pub fn system_aggregate(
        &self,
        config_path: Option<FilePath>,
        raster_backend: Option<String>,
    ) -> Result<Arc<dyn ISystemAggregate>, CliError> {
        Self::build_and_track(&self.active_systems, config_path, raster_backend)
    }

    /// Build a [`SystemCommand`] for the given optional config and backend.
    ///
    /// # Errors
    ///
    /// Returns [`CliError::Usage`] when configuration loading fails.
    pub fn system_command(
        &self,
        config_path: Option<FilePath>,
        raster_backend: Option<String>,
    ) -> Result<SystemCommand, CliError> {
        Ok(SystemCommand::new(
            self.system_aggregate(config_path, raster_backend)?,
        ))
    }

    /// Build the default [`ScriptingAggregate`].
    #[must_use]
    pub fn scripting_aggregate(&self) -> Arc<dyn ScriptingAggregate> {
        Arc::new(ScriptingOrchestratorAggregate(ScriptingContainer::new()))
    }

    /// Build a [`ScriptingCommand`].
    #[must_use]
    pub fn scripting_command(&self) -> ScriptingCommand {
        ScriptingCommand::new(self.scripting_aggregate())
    }

    /// Build the default [`AnimatorAggregate`].
    #[must_use]
    pub fn animator_aggregate(&self) -> Arc<dyn AnimatorAggregate> {
        Arc::new(build_animator_orchestrator(None, None, None))
    }

    /// Build an [`AnimatorCommand`].
    #[must_use]
    pub fn animator_command(&self) -> AnimatorCommand {
        AnimatorCommand::new(self.animator_aggregate())
    }

    /// Build a [`DebugCommand`] with default scripting and animator aggregates.
    #[must_use]
    pub fn debug_command(&self) -> crate::surface_cli_debug_command::DebugCommand {
        let compositor = psd_compositor::root_compositor_container::CompositorContainer::new()
            .with_aggregates(self.scripting_aggregate(), self.animator_aggregate());
        let aggregator = compositor
            .orchestrator()
            .expect("orchestrator must be available after with_aggregates");
        crate::surface_cli_debug_command::DebugCommand::new(
            self.scripting_aggregate(),
            self.animator_aggregate(),
            Arc::clone(aggregator),
        )
    }

    

    /// Build a [`DiagnosticsCommand`].
    #[must_use]
    pub const fn diagnostics_command(&self) -> DiagnosticsCommand {
        DiagnosticsCommand::new()
    }

    /// Build an [`InteractiveStudio`] with all injected surface commands.
    ///
    /// # Errors
    ///
    /// Returns [`CliError`] if the initial `SystemContainer` configuration fails.
    pub fn interactive_studio(&self) -> Result<InteractiveStudio, CliError> {
        let scripting_agg = self.scripting_aggregate();
        let scripting_cmd = ScriptingCommand::new(Arc::clone(&scripting_agg));
        let animator_cmd = self.animator_command();
        let system_cmd = self.system_command(None, None)?;
        let active_ref = Arc::clone(&self.active_systems);
        let factory: SystemCommandFactory = Box::new(move |cfg: Option<FilePath>| {
            let agg = Self::build_and_track(&active_ref, cfg, None)?;
            Ok(SystemCommand::new(agg))
        });

        Ok(InteractiveStudio::new(
            scripting_cmd,
            animator_cmd,
            self.debug_command(),
            system_cmd,
            scripting_agg,
            factory,
        ))
    }

    /// Cancel any active render tracked by this container on shutdown.
    ///
    /// Cancels each tracked aggregate *only if* it reports an active render,
    /// so earlier actions' aggregates are not touched.
    pub fn cancel_active_render(&self) {
        let aggregates = {
            let guard = lock_unpoisoned(&self.active_systems);
            guard.clone()
        };
        for agg in &aggregates {
            // `get_state(None)` returns the active/last run's stage; only
            // cancel when the run is not yet terminal (so we don't touch
            // aggregates that finished their work).
            let state = match agg.execute(SystemRequestVO::get_state(None)) {
                Ok(resp) => resp.state,
                Err(err) => {
                    tracing::debug!("cancel-on-shutdown-state-check-failed: {err}");
                    continue;
                }
            };
            let Some(stage) = state else { continue };
            if stage.is_terminal() {
                continue;
            }
            if let Err(err) = agg.execute(SystemRequestVO::cancel_render(None))
                && !matches!(err, SystemDomainError::Validation(_))
            {
                tracing::error!("cancel-on-shutdown-failed: {err}");
            }
        }
    }
}
