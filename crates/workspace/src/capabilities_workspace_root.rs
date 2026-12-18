//! Capability for resolving the default workspace root.

use std::path::PathBuf;

use crate::contract_workspace_protocol::IWorkspaceRootProtocol;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability for resolving the default workspace root path.
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesWorkspaceRoot;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IWorkspaceRootProtocol for CapabilitiesWorkspaceRoot {
    fn resolve_default_root(&self) -> PathBuf {
        std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."))
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesWorkspaceRoot {
    /// Construct a new `CapabilitiesWorkspaceRoot`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
