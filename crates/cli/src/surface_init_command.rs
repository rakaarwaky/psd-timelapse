//! `psd-cli` — Init command surface.
//!
//! AES406 Smart surface: prepares the workspace via `WorkspaceContainer`.
//! No business logic.

use psd_workspace::{
    taxonomy_workspace_vo::{WorkspaceOperationVO, WorkspaceRequestVO, WorkspaceResponseVO},
    IWorkspaceAggregate,
    WorkspaceContainer,
};

/// Run the `init` subcommand: prepare `.gitignore` and `.psd` symlink.
///
/// Returns 0 on success, 1 on failure.
#[must_use]
pub fn run_init(args: &[String]) -> i32 {
    let as_str: Vec<&str> = args.iter().map(|s| s.as_str()).collect();
    parse_init_args(&as_str)
}

fn parse_init_args(args: &[&str]) -> i32 {
    if !args.is_empty() {
        eprintln!("usage error: init accepts no arguments");
        return 1;
    }
    let container = WorkspaceContainer::new();
    let aggregate = container.orchestrator();
    let mut code = 0;
    for operation in [
        WorkspaceOperationVO::Gitignore,
        WorkspaceOperationVO::Psd,
    ] {
        let request = WorkspaceRequestVO::new(operation);
        match aggregate.execute(request) {
            Ok(response) => {
                render_response(response);
            }
            Err(err) => {
                eprintln!("init error: {err}");
                code = 1;
            }
        }
    }
    code
}

fn render_response(response: WorkspaceResponseVO) {
    let op = match response.operation {
        WorkspaceOperationVO::Gitignore => "gitignore",
        WorkspaceOperationVO::Psd => "psd-symlink",
    };
    match &response.path {
        Some(path) => {
            if response.changed {
                eprintln!("init: prepared {op} at {}", path.value);
            } else {
                eprintln!("init: {op} already present at {}", path.value);
            }
        }
        None => eprintln!("init: workspace prepared ({op})"),
    }
}
