//! `psd-workspace` — Workspace crate: .psd gitignore and XDG data symlinks.
//!
//! AES 7-layer crate exposing three capabilities:
//! - `capabilities_workspace_gitignore` — set `.psd` to gitignore
//! - `capabilities_workspace_psd` — create symlink from XDG data to cwd
//! - `capabilities_workspace_root` — resolve the default workspace root

#![forbid(unsafe_code)]

pub mod agent_workspace_orchestrator;
pub mod capabilities_workspace_gitignore;
pub mod capabilities_workspace_psd;
pub mod capabilities_workspace_root;
pub mod contract_workspace_aggregate;
pub mod contract_workspace_protocol;
pub mod root_workspace_container;
pub mod taxonomy_workspace_error;
pub mod taxonomy_workspace_vo;

pub use agent_workspace_orchestrator::WorkspaceOrchestrator;
pub use capabilities_workspace_gitignore::CapabilitiesWorkspaceGitignore;
pub use capabilities_workspace_psd::CapabilitiesWorkspacePsd;
pub use capabilities_workspace_root::CapabilitiesWorkspaceRoot;
pub use contract_workspace_aggregate::IWorkspaceAggregate;
pub use contract_workspace_protocol::{
    IWorkspaceGitignoreProtocol, IWorkspacePsdProtocol, IWorkspaceRootProtocol,
};
pub use root_workspace_container::{WorkspaceContainer, build_workspace_orchestrator};
pub use taxonomy_workspace_error::WorkspaceDomainError;
pub use taxonomy_workspace_vo::{WorkspaceOperationVO, WorkspaceRequestVO, WorkspaceResponseVO};
