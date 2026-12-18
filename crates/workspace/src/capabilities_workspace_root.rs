//! Capability for resolving the default workspace root.

use psd_shared::taxonomy_common_vo::FilePath;

use crate::contract_workspace_protocol::IWorkspaceRootProtocol;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability for resolving the default workspace root path.
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesWorkspaceRoot;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IWorkspaceRootProtocol for CapabilitiesWorkspaceRoot {
    fn resolve_default_root(&self) -> FilePath {
        let cwd = std::env::current_dir()
            .map(|path| path.to_string_lossy().into_owned())
            .unwrap_or_else(|_| ".".to_string());
        FilePath::new(cwd)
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
