//! `psd-cli` — Init command surface.
//!
//! AES406 Smart surface: prepares the workspace via the injected workspace
//! aggregate. No business logic and no container composition (ARCH-S1-001).

use psd_workspace::taxonomy_workspace_vo::{
    WorkspaceOperationVO, WorkspaceRequestVO, WorkspaceResponseVO,
};

use crate::contract_cli_dependency_aggregate::CliDependencyAggregate;

/// Run the `init` subcommand: prepare `.gitignore` and `.psd` symlink.
///
/// Returns 0 on success, 1 on failure.
#[must_use]
pub fn run_init(args: &[String], dependencies: &CliDependencyAggregate) -> i32 {
    let as_str: Vec<&str> = args.iter().map(|s| s.as_str()).collect();
    parse_init_args(&as_str, dependencies)
}

fn parse_init_args(args: &[&str], dependencies: &CliDependencyAggregate) -> i32 {
    // `init --help` prints usage and exits 0 (BE-S1-001).
    if args.iter().any(|a| *a == "--help" || *a == "-h") {
        eprintln!("init\n\nPrepares the workspace (.gitignore entries + .psd symlink).");
        return 0;
    }
    if !args.is_empty() {
        eprintln!("usage error: init accepts no arguments");
        return 1;
    }
    let aggregate = dependencies.workspace();
    let mut code = 0;
    for operation in [WorkspaceOperationVO::Gitignore, WorkspaceOperationVO::Psd] {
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
