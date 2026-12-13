//! Public aggregate contract for the local P0 System controller.
//!
//! AES402: exactly one public `execute` entry point over the feature.
//! Consumers pass a `SystemRequestVO` and receive a `SystemResponseVO`;
//! the agent behind this aggregate dispatches to the six protocol subsystems
//! in `contract_system_protocol.rs`.

use crate::taxonomy_system_error::SystemDomainError;
use crate::taxonomy_system_request_vo::{SystemRequestVO, SystemResponseVO};

/// Single entry point over the System feature (AES402).
pub trait ISystemAggregate: Send + Sync {
    /// Run the requested operation and return its response envelope.
    ///
    /// # Errors
    ///
    /// Returns `SystemDomainError` when validation, configuration, or execution fails.
    fn execute(&self, request: SystemRequestVO) -> Result<SystemResponseVO, SystemDomainError>;
}
