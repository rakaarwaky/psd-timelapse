//! Debug aggregate.
//!
//! Mirrors `modules/debug/src/contract_debug_aggregate.py`.
//! AES402: exactly one public `execute` entry point over the feature.

use crate::taxonomy_debug_error::DebugDomainError;
use crate::taxonomy_debug_vo::{DebugRequestVO, DebugResponseVO};

/// Single-entry-point aggregate interface for the visual-debug feature.
pub trait DebugAggregate: Send + Sync {
    /// Run one requested debug verb and return its response.
    ///
    /// # Errors
    ///
    /// Returns [`DebugDomainError`] if validation, staging, rasterization, or
    /// I/O fails.
    fn execute(&self, request: &DebugRequestVO) -> Result<DebugResponseVO, DebugDomainError>;
}
