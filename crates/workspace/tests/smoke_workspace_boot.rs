//! Smoke test: Workspace crate boots (AES704).

use psd_workspace::WorkspaceContainer;

#[test]
fn smoke_workspace_container_boots() {
    let container = WorkspaceContainer::new();
    let _orchestrator = container.orchestrator();
}
