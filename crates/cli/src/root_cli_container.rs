//! Composition root for the PSD Timelapse CLI surface (AES702).
//!
//! Wires `SystemContainer`, `ScriptingContainer`, `AnimatorContainer`, and
//! `DebugContainer` into the L3 CLI surface commands (`SystemCommand`,
//! `ScriptingCommand`, `AnimatorCommand`, `DebugCommand`, `DiagnosticsCommand`,
//! and `InteractiveStudio`).

use std::sync::{Arc, Mutex};

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_animator::root_animator_container::build_animator_orchestrator;
use psd_debug::root_debug_container::DebugContainer;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::root_scripting_container::ScriptingContainer;
use psd_scripting::taxonomy_scripting_error::ScriptingError;
use psd_scripting::taxonomy_scripting_vo::{ScriptingRequestVO, ScriptingResponseVO};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::root_system_container::{SystemContainer, SystemContainerOverrides};
use psd_system::taxonomy_system_error::SystemDomainError;
use psd_system::taxonomy_system_request_vo::SystemRequestVO;

use crate::surface_cli_animator_command::AnimatorCommand;
use crate::surface_cli_debug_command::DebugCommand;
use crate::surface_cli_diagnostics_command::DiagnosticsCommand;
use crate::surface_cli_interactive_command::{InteractiveStudio, SystemCommandFactory};
use crate::surface_cli_scripting_command::ScriptingCommand;
use crate::surface_cli_system_command::SystemCommand;
use crate::taxonomy_cli_error::CliError;

struct ScriptingContainerAggregate(ScriptingContainer);

impl ScriptingAggregate for ScriptingContainerAggregate {
    fn execute(&self, request: ScriptingRequestVO) -> Result<ScriptingResponseVO, ScriptingError> {
        self.0.orchestrator().execute(request)
    }
}

/// Composition root owning CLI surface command wiring and active-render tracking.
pub struct CliContainer {
    active_system: Arc<Mutex<Option<Arc<dyn ISystemAggregate>>>>,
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
            active_system: Arc::new(Mutex::new(None)),
        }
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
        let mut guard = self.active_system.lock().unwrap_or_else(|e| e.into_inner());
        *guard = Some(Arc::clone(&agg));
        Ok(agg)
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
        Arc::new(ScriptingContainerAggregate(ScriptingContainer::new()))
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

    /// Build a [`DebugCommand`].
    #[must_use]
    pub fn debug_command(&self) -> DebugCommand {
        let container = DebugContainer::default();
        DebugCommand::new(container.debug_aggregate())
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
        let debug_cmd = self.debug_command();
        let active_ref = Arc::clone(&self.active_system);
        let factory: SystemCommandFactory = Box::new(move |cfg: Option<FilePath>| {
            let container = SystemContainer::new(SystemContainerOverrides {
                config_path: cfg,
                ..SystemContainerOverrides::default()
            });
            container
                .configuration
                .load()
                .map_err(|err| CliError::Usage(err.to_string()))?;
            let agg = container.aggregate();
            let mut guard = active_ref.lock().unwrap_or_else(|e| e.into_inner());
            *guard = Some(Arc::clone(&agg));
            Ok(SystemCommand::new(agg))
        });

        Ok(InteractiveStudio::new(
            scripting_cmd,
            animator_cmd,
            system_cmd,
            scripting_agg,
            debug_cmd,
            factory,
        ))
    }

    /// Cancel any active render tracked by this container on shutdown.
    pub fn cancel_active_render(&self) {
        let maybe_agg = {
            let guard = self.active_system.lock().unwrap_or_else(|e| e.into_inner());
            guard.as_ref().map(Arc::clone)
        };
        if let Some(agg) = maybe_agg
            && let Err(err) = agg.execute(SystemRequestVO::cancel_render(None))
            && !matches!(err, SystemDomainError::Validation(_))
        {
            tracing::error!("cancel-on-shutdown-failed: {err}");
        }
    }
}
