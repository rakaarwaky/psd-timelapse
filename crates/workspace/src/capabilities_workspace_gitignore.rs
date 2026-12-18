//! Capability for ensuring `.psd` is listed in `.gitignore`.

use std::path::{Path, PathBuf};

use crate::contract_workspace_protocol::IWorkspaceGitignoreProtocol;
use crate::taxonomy_workspace_vo::WorkspaceDomainError;

// ─── Block 1: Module Declaration ────────────────────────────────────────────

/// Capability for ensuring `.psd` entries exist in a workspace `.gitignore`.
#[derive(Debug, Clone, Copy, Default)]
pub struct CapabilitiesWorkspaceGitignore;

// ─── Block 2: Module Contract ───────────────────────────────────────────────

impl IWorkspaceGitignoreProtocol for CapabilitiesWorkspaceGitignore {
    fn ensure_psd_gitignored(
        &self,
        workspace_root: &Path,
    ) -> Result<PathBuf, WorkspaceDomainError> {
        let gitignore_path = workspace_root.join(".gitignore");
        let entry = ".psd";

        let existing = if gitignore_path.exists() {
            std::fs::read_to_string(&gitignore_path).map_err(|error| {
                WorkspaceDomainError::new(format!(
                    "failed to read .gitignore '{}': {error}",
                    gitignore_path.display()
                ))
            })?
        } else {
            String::new()
        };

        let already_present = existing.lines().any(|line| line.trim() == entry);
        if already_present {
            return Ok(gitignore_path);
        }

        let mut new_content = existing;
        if !new_content.is_empty() && !new_content.ends_with('\n') {
            new_content.push('\n');
        }
        new_content.push_str(entry);
        new_content.push('\n');

        std::fs::write(&gitignore_path, new_content).map_err(|error| {
            WorkspaceDomainError::new(format!(
                "failed to write .gitignore '{}': {error}",
                gitignore_path.display()
            ))
        })?;

        Ok(gitignore_path)
    }
}

// ─── Block 3: Module Helpers ────────────────────────────────────────────────

impl CapabilitiesWorkspaceGitignore {
    /// Construct a new `CapabilitiesWorkspaceGitignore`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }
}
