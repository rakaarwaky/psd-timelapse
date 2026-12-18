//! Public aggregate contract for the Animator pipeline.
//!
//! AES402: exactly one public `execute` entry point over the feature. The
//! per-stage verbs live on the `IAnimatorProtocol` seam
//! (`contract_animator_protocol.rs`); the concrete orchestrator's `execute`
//! dispatches on the request operation enum and delegates to its own
//! capability implementation.

use crate::taxonomy_animator_error::AnimatorDomainError;
use crate::taxonomy_animator_request::AnimatorRequestVO;
use crate::taxonomy_animator_response::AnimatorResponseVO;

/// Single entry point over the Animator feature.
pub trait AnimatorAggregate: Send + Sync {
    /// Run one requested Animator verb and return its response envelope.
    fn execute(
        &self,
        request: AnimatorRequestVO,
    ) -> Result<AnimatorResponseVO, AnimatorDomainError>;
}
