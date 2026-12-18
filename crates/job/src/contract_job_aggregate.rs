//! Public aggregate contract for the Job feature.
//!
//! AES402: exactly one public `execute` entry point over the feature. The
//! per-stage verbs live on per-capability protocols (`contract_job_protocol.rs`);
//! the concrete orchestrator's `execute` dispatches on the request operation
//! enum and delegates to its own capability implementations.

use crate::taxonomy_job_error::JobError;
use crate::taxonomy_job_request::JobRequestVO;
use crate::taxonomy_job_response::JobResponseVO;

/// Single entry point over the Job feature.
pub trait IJobAggregate: Send + Sync {
    /// Run one requested Job verb and return its response envelope.
    fn execute(&self, request: JobRequestVO) -> Result<JobResponseVO, JobError>;
}
