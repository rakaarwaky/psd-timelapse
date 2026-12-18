//! Shared test helpers for `psd-api` integration and e2e tests.

use std::sync::Arc;

use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;
use psd_scripting::root_scripting_container::ScriptingContainer;
use psd_scripting::taxonomy_scripting_error::ScriptingError;
use psd_scripting::taxonomy_scripting_request::ScriptingRequestVO;
use psd_scripting::taxonomy_scripting_response::ScriptingResponseVO;

/// Construct a `ScriptingAggregate` backed by a real `ScriptingContainer`.
pub fn default_scripting() -> Arc<dyn ScriptingAggregate> {
    Arc::new(TestScriptingContainer(ScriptingContainer::new()))
}

struct TestScriptingContainer(ScriptingContainer);

impl ScriptingAggregate for TestScriptingContainer {
    fn execute(&self, request: ScriptingRequestVO) -> Result<ScriptingResponseVO, ScriptingError> {
        self.0.orchestrator().execute(request)
    }
}
