//! Capability for creating a symlink from the XDG data directory into the workspace.

use std::path::{Path, PathBuf};

use crate::contract_workspace_protocol::IWorkspacePsdProtocol;
use crate::taxonomy_workspace_vo::WorkspaceDomainError;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability for linking the XDG data directory into a workspace.
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesWorkspacePsd;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IWorkspacePsdProtocol for CapabilitiesWorkspacePsd {
    fn link_xdg_data(&self, workspace_root: &Path) -> Result<PathBuf, WorkspaceDomainError> {
        let data_dir = psd_shared::taxonomy_xdg_paths_vo::XDGPaths::data_dir();
        let link_path = workspace_root.join(".psd");

        if link_path.exists() || link_path.is_symlink() {
            return Ok(link_path);
        }

        std::os::unix::fs::symlink(&data_dir, &link_path).map_err(|error| {
            WorkspaceDomainError::new(format!(
                "failed to create symlink '{}' -> '{}': {error}",
                link_path.display(),
                data_dir.display()
            ))
        })?;

        Ok(link_path)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesWorkspacePsd {
    /// Construct a new `CapabilitiesWorkspacePsd`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
