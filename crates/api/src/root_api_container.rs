//! Composition root for the local PSD Timelapse API surface.
//!
//! Wires `SystemContainer` (`ISystemAggregate`) and `ScriptingContainer`
//! (`ScriptingAggregate`) into `ApiController` and exposes the Axum `Router`.

use std::sync::Arc;

use axum::Router;

use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::root_scripting_container::ScriptingContainer;
use psd_scripting::taxonomy_scripting_error::ScriptingError;
use psd_scripting::taxonomy_scripting_vo::{ScriptingRequestVO, ScriptingResponseVO};
use psd_shared::taxonomy_common_vo::FilePath;
use psd_system::contract_system_aggregate::ISystemAggregate;
use psd_system::root_system_container::{SystemContainer, SystemContainerOverrides};

use crate::surface_api_controller::ApiController;

struct ContainerScriptingAggregate(ScriptingContainer);

impl ScriptingAggregate for ContainerScriptingAggregate {
    fn execute(&self, request: ScriptingRequestVO) -> Result<ScriptingResponseVO, ScriptingError> {
        self.0.orchestrator().execute(request)
    }
}

/// Wire the Axum HTTP surface onto the local System and Scripting aggregates.
pub struct ApiContainer {
    system: SystemContainer,
    scripting: Arc<dyn ScriptingAggregate>,
    controller: ApiController,
    router: Router,
}

impl ApiContainer {
    /// Construct an `ApiContainer` with optional explicit System config path.
    #[must_use]
    pub fn new(config_path: Option<FilePath>) -> Self {
        let system = SystemContainer::new(SystemContainerOverrides {
            config_path,
            ..SystemContainerOverrides::default()
        });
        let scripting: Arc<dyn ScriptingAggregate> =
            Arc::new(ContainerScriptingAggregate(ScriptingContainer::new()));
        let orchestrator: Arc<dyn ISystemAggregate> = system.aggregate();
        let controller = ApiController::new(orchestrator, Arc::clone(&scripting));
        let router = controller.router();
        Self {
            system,
            scripting,
            controller,
            router,
        }
    }

    /// Construct an `ApiContainer` from explicit injected aggregates (for tests).
    #[must_use]
    pub fn with_aggregates(
        orchestrator: Arc<dyn ISystemAggregate>,
        scripting: Arc<dyn ScriptingAggregate>,
    ) -> Self {
        let system = SystemContainer::default();
        let controller = ApiController::new(orchestrator, Arc::clone(&scripting));
        let router = controller.router();
        Self {
            system,
            scripting,
            controller,
            router,
        }
    }

    /// Return the Axum `Router` for serving or testing.
    pub fn router(&self) -> Router {
        self.router.clone()
    }

    /// Return the API controller surface.
    #[must_use]
    pub const fn controller(&self) -> &ApiController {
        &self.controller
    }

    /// Return the wired `SystemContainer`.
    #[must_use]
    pub const fn system(&self) -> &SystemContainer {
        &self.system
    }

    /// Return the wired `ScriptingAggregate`.
    #[must_use]
    pub fn scripting(&self) -> &Arc<dyn ScriptingAggregate> {
        &self.scripting
    }
}

/// Construct the default `ScriptingAggregate` without building a `SystemContainer`.
/// Intended for tests that need a real scripting surface alongside an injected mock system.
#[must_use]
pub fn default_scripting() -> Arc<dyn ScriptingAggregate> {
    Arc::new(ContainerScriptingAggregate(ScriptingContainer::new()))
}
