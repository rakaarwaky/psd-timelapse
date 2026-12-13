//! Coordinate the debug composition feature's dispatch.
//!
//! Mirrors `modules/debug/src/agent_debug_orchestrator.py`.
//! AES405 keeps this agent thin: it injects the Debug aggregate it orchestrates
//! together with the Scripting and Animator aggregates (3 subsystems, AES405-11
//! satisfied), and forwards every request to the aggregate's single `execute`
//! entry point.

use std::sync::Arc;

use psd_animator::contract_animator_aggregate::AnimatorAggregate;
use psd_scripting::contract_scripting_aggregate::ScriptingAggregate;

use crate::contract_debug_aggregate::DebugAggregate;
use crate::taxonomy_debug_error::DebugDomainError;
use crate::taxonomy_debug_vo::{DebugRequestVO, DebugResponseVO};

// ─── Block 1: Module Declaration ─────────────────────────────────────────────

/// Single entry point over the visual-debug feature.
pub struct DebugOrchestrator {
    capability: Arc<dyn DebugAggregate>,
    scripting: Arc<dyn ScriptingAggregate>,
    animator: Arc<dyn AnimatorAggregate>,
}

impl DebugOrchestrator {
    /// Construct a `DebugOrchestrator` with its three injected protocol subsystems.
    #[must_use]
    pub fn new(
        capability: Arc<dyn DebugAggregate>,
        scripting: Arc<dyn ScriptingAggregate>,
        animator: Arc<dyn AnimatorAggregate>,
    ) -> Self {
        Self {
            capability,
            scripting,
            animator,
        }
    }
}

// ─── Block 2: Module Contract ────────────────────────────────────────────────

impl DebugAggregate for DebugOrchestrator {
    fn execute(&self, request: &DebugRequestVO) -> Result<DebugResponseVO, DebugDomainError> {
        self.capability.execute(request)
    }
}

// ─── Block 3: Module Helpers ──────────────────────────────────────────────────

impl DebugOrchestrator {
    /// Return the injected Scripting aggregate.
    #[must_use]
    pub fn scripting(&self) -> &Arc<dyn ScriptingAggregate> {
        &self.scripting
    }

    /// Return the injected Animator aggregate.
    #[must_use]
    pub fn animator(&self) -> &Arc<dyn AnimatorAggregate> {
        &self.animator
    }

    /// Return the injected Debug composition capability.
    #[must_use]
    pub fn capability(&self) -> &Arc<dyn DebugAggregate> {
        &self.capability
    }
}
