//! Public aggregate contract for the production Scripting pipeline.
//!
//! AES402: exactly one public `execute` entry point over the feature. The
//! per-stage verbs live on the capability-seam protocol
//! (`contract_scripting_protocol.rs`); the concrete orchestrator's `execute`
//! dispatches on `ScriptingOperationVO` and delegates to its injected
//! protocols.

use crate::taxonomy_scripting_error::ScriptingError;
use crate::taxonomy_scripting_request::ScriptingRequestVO;
use crate::taxonomy_scripting_response::ScriptingResponseVO;

/// Single entry point over the Scripting feature.
pub trait ScriptingAggregate: Send + Sync {
    /// Run one requested Scripting verb and return its response envelope.
    fn execute(&self, request: ScriptingRequestVO) -> Result<ScriptingResponseVO, ScriptingError>;
}
