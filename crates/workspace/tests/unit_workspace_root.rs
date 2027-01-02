//! Unit tests for `CapabilitiesWorkspaceRoot` (default root resolution) and
//! the root fallback/override paths in `WorkspaceOrchestrator`.

use std::fs;
use std::sync::Arc;

use psd_shared::taxonomy_common_vo::FilePath;
use psd_workspace::contract_workspace_protocol::IWorkspaceRootProtocol;
use psd_workspace::{
    CapabilitiesWorkspaceRoot, IWorkspaceAggregate, WorkspaceOperationVO, WorkspaceRequestVO,
    build_workspace_orchestrator,
};
use tempfile::tempdir;

// ─── default root resolution ────────────────────────────────────────────────

#[test]
fn resolve_default_root_is_cwd_based() {
    // Read the cwd at test time and compare against the VO value; do NOT
    // mutate the process cwd (tests run in parallel).
    let cwd = std::env::current_dir().expect("current_dir");
    let capability = CapabilitiesWorkspaceRoot::new();
    let resolved = capability.resolve_default_root();
    assert_eq!(resolved, FilePath::from(cwd.to_path_buf()));
    // The `".` fallback branch only fires when `std::env::current_dir()`
    // fails (deleted cwd), so it is not directly assertable from a test.
}

// ─── orchestrator root fallback + override ──────────────────────────────────

/// Root capability stub returning a fixed directory, so the orchestrator's
/// default-root fallback can be exercised without touching the process cwd.
struct StubRoot {
    root: FilePath,
}

impl IWorkspaceRootProtocol for StubRoot {
    fn resolve_default_root(&self) -> FilePath {
        self.root.clone()
    }
}

#[test]
fn orchestrator_gitignore_without_root_uses_default_root_fallback() {
    let dir = tempdir().expect("tempdir");
    let orchestrator = build_workspace_orchestrator(
        None,
        None,
        Some(Arc::new(StubRoot {
            root: FilePath::from(dir.path().to_path_buf()),
        })),
    );
    let request = WorkspaceRequestVO::new(WorkspaceOperationVO::Gitignore);
    assert!(request.workspace_root.is_none());

    let response = orchestrator.execute(request).expect("execute");
    assert_eq!(response.operation, WorkspaceOperationVO::Gitignore);
    assert!(response.changed);
    let gitignore = dir.path().join(".gitignore");
    assert_eq!(
        response.path.expect("response path"),
        FilePath::from(gitignore.clone())
    );
    assert_eq!(
        fs::read_to_string(&gitignore).expect("read .gitignore"),
        ".psd\n*.psd\n"
    );
}

#[test]
fn orchestrator_gitignore_with_root_override_uses_override() {
    let fallback_dir = tempdir().expect("tempdir (fallback)");
    let override_dir = tempdir().expect("tempdir (override)");
    let orchestrator = build_workspace_orchestrator(
        None,
        None,
        Some(Arc::new(StubRoot {
            root: FilePath::from(fallback_dir.path().to_path_buf()),
        })),
    );
    let request = WorkspaceRequestVO::new(WorkspaceOperationVO::Gitignore)
        .with_workspace_root(FilePath::from(override_dir.path().to_path_buf()));

    let response = orchestrator.execute(request).expect("execute");
    assert_eq!(response.operation, WorkspaceOperationVO::Gitignore);
    assert!(response.changed);
    let gitignore = override_dir.path().join(".gitignore");
    assert_eq!(
        response.path.expect("response path"),
        FilePath::from(gitignore.clone())
    );
    assert_eq!(
        fs::read_to_string(&gitignore).expect("read .gitignore"),
        ".psd\n*.psd\n"
    );
    assert!(
        !fallback_dir.path().join(".gitignore").exists(),
        "override must win over the resolved default root"
    );
}
