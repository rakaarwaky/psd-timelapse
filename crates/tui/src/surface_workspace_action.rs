//! `psd-tui` — Workspace tab effects: `init` plus the read-only status probe.
//!
//! AES406 smart surface: `init` is the same two workspace operations the CLI
//! command runs (`.gitignore` entry, then the `.psd` link), so running it from
//! the TUI leaves the workspace in the exact state `psd-timelapse init` leaves.

use std::path::PathBuf;

use psd_workspace::taxonomy_workspace_vo::{WorkspaceOperationVO, WorkspaceRequestVO};

use crate::contract_tui_dependency_aggregate::TuiDependencyAggregate;
use crate::taxonomy_tui_state_vo::InteractiveTuiState;
use crate::taxonomy_tui_toast_vo::TuiToast;

/// Run `init` (both workspace operations) and refresh the Workspace tab.
pub fn run_workspace_init(state: &mut InteractiveTuiState, dependencies: &TuiDependencyAggregate) {
    let aggregate = dependencies.workspace();
    let mut notes = Vec::new();
    for operation in [WorkspaceOperationVO::Gitignore, WorkspaceOperationVO::Psd] {
        match aggregate.execute(WorkspaceRequestVO::new(operation)) {
            Ok(response) => notes.push(workspace_note(operation, response.changed)),
            Err(err) => {
                refresh_workspace(state);
                state.toast = TuiToast::error(format!("init error: {err}"));
                return;
            }
        }
    }
    refresh_workspace(state);
    state.toast = TuiToast::success(format!("workspace ready — {}", notes.join(", ")));
}

/// One phrase per operation describing what `init` changed.
fn workspace_note(operation: WorkspaceOperationVO, changed: bool) -> String {
    let name = match operation {
        WorkspaceOperationVO::Gitignore => ".gitignore",
        WorkspaceOperationVO::Psd => ".psd link",
    };
    if changed {
        format!("{name} created")
    } else {
        format!("{name} already present")
    }
}

/// Read-only workspace status for the Workspace tab (`init` invariants).
pub fn refresh_workspace(state: &mut InteractiveTuiState) {
    let root = PathBuf::from(&state.workspace.root);
    let gitignore_ok = std::fs::read_to_string(root.join(".gitignore"))
        .is_ok_and(|text| text.lines().any(|line| line.trim() == ".psd"));
    let link = root.join(".psd");
    let psd_link_ok = link.exists() || link.is_symlink();
    let psd_link_target = std::fs::read_link(&link)
        .ok()
        .map(|target| target.to_string_lossy().into_owned());
    state.workspace.gitignore_ok = gitignore_ok;
    state.workspace.psd_link_ok = psd_link_ok;
    state.workspace.psd_link_target = psd_link_target;
}
