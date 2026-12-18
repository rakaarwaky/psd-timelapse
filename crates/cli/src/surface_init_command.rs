//! `psd-cli` — Init command surface for workspace preparation.
//!
//! AES406 Smart surface: maps `init` args to `WorkspaceRequestVO`, delegates
//! to the workspace aggregate (gitignore + psd symlink), renders results.
//! No business logic.

use crate::taxonomy_cli_error::CliError;
use psd_workspace::{
    taxonomy_workspace_vo::{WorkspaceOperationVO, WorkspaceRequestVO, WorkspaceResponseVO},
    WorkspaceContainer,
};

/// Run the `init` subcommand and render results to stderr.
///
/// Executes both gitignore and psd-symlink operations in sequence.
/// Returns 0 on success, 1 on failure.
#[must_use]
pub fn run_init(_args: &[String]) -> i32 {
    let container = WorkspaceContainer::new();
    let aggregate = container.orchestrator();

    let mut max_code = 0;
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
                max_code = 1;
            }
        }
    }
    max_code
}

/// Render a `WorkspaceResponseVO` to stderr (human-readable, no parsing).
fn render_response(response: WorkspaceResponseVO) {
    let op = match response.operation {
        WorkspaceOperationVO::Gitignore => "gitignore",
        WorkspaceOperationVO::Psd => "psd-symlink",
    };
    match &response.path {
        Some(path) => {
            if response.changed {
                eprintln!("init: prepared {op} at {}", path.0);
            } else {
                eprintln!("init: {op} already present at {}", path.0);
            }
        }
        None => eprintln!("init: workspace prepared ({op})"),
    }
}

/// Parse `init` args (no operands accepted).
fn parse_init_args(args: &[&str]) -> Result<(), CliError> {
    if !args.is_empty() {
        return Err(CliError::UnknownVerb(args[0].to_owned()));
    }
    Ok(())
}
