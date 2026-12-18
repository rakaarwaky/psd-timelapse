//! `psd-cli` — Init command surface for workspace preparation.
//!
//! AES406 Smart surface: maps `init` args to `WorkspaceRequestVO`, delegates
//! to workspace aggregate, prepares .gitignore + XDG symlink. No business logic.

use crate::taxonomy_cli_error::CliError;
use psd_workspace::{
    WorkspaceContainer,
    WorkspaceOperationVO,
    WorkspaceRequestVO,
};

/// Run the `init` subcommand and prepare workspace (gitignore + psd symlink).
pub fn run_init(args: &[String]) -> i32 {
    let as_str: Vec<&str> = args.iter().map(|s| s.as_str()).collect();
    match parse_init_args(&as_str) {
        Ok(request) => {
            let container = WorkspaceContainer::new();
            let orchestrator = container.orchestrator();
            match orchestrator.execute(request) {
                Ok(response) => {
                    render_response(response);
                    0
                }
                Err(err) => {
                    eprintln!("init error: {err}");
                    1
                }
            }
        }
        Err(err) => {
            eprintln!("usage error: {err}");
            1
        }
    }
}

/// Parsed init subcommand (currently no operands; always prepares both gitignore and psd symlink).
#[derive(Debug, Clone)]
struct InitVerb;

impl InitVerb {
    fn to_request(self) -> Result<WorkspaceRequestVO, CliError> {
        Ok(WorkspaceRequestVO::new(WorkspaceOperationVO::Gitignore))
    }
}

/// Parse init args (empty only).
fn parse_init_args(args: &[&str]) -> Result<WorkspaceRequestVO, CliError> {
    if !args.is_empty() {
        return Err(CliError::UnknownVerb("init".to_owned()));
    }
    InitVerb.to_request()
}

/// Render workspace response.
fn render_response(response: WorkspaceResponseVO) {
    match response {
        WorkspaceResponseVO { operation: WorkspaceOperationVO::Gitignore, path: Some(p), changed: true, .. } => {
            eprintln!("prepared gitignore at {:?}", p.value);
        }
        WorkspaceResponseVO { operation: WorkspaceOperationVO::Psd, path: Some(p), changed: true, .. } => {
            eprintln!("prepared psd symlink at {:?}", p.value);
        }
        _ => {
            eprintln!("workspace prepared (no changes or no path)");
        }
    }
}
