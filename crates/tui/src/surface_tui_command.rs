//! `psd-tui` — The `psd-timelapse tui` command surface (DS-TUI-002).
//!
//! AES406 smart surface: it owns argument handling, the usage error, and the
//! process exit code, then delegates the session to the controller. `tui` takes
//! no arguments on purpose — everything else is a keystroke, so a scripted
//! caller can never half-configure an interactive screen.

use crate::contract_tui_dependency_aggregate::TuiDependencyAggregate;
use crate::surface_tui_session_controller::run_session;
use crate::taxonomy_tui_constant::TUI_USAGE;

/// Exit code when the command finished and the terminal was restored.
const EXIT_OK: i32 = 0;

/// Exit code for a usage or runtime error.
const EXIT_ERROR: i32 = 1;

/// Run the `tui` command. Returns the process exit code.
#[must_use]
pub fn run_tui_command(args: &[String], dependencies: TuiDependencyAggregate) -> i32 {
    match args.first().map(String::as_str) {
        Some("--help" | "-h" | "help") if args.len() == 1 => {
            eprintln!("{TUI_USAGE}");
            EXIT_OK
        }
        Some(other) => {
            eprintln!("usage error: tui accepts no arguments (got '{other}')");
            eprintln!("hint: press ? inside the TUI for the keyboard map");
            EXIT_ERROR
        }
        None => match run_session(dependencies) {
            Ok(()) => EXIT_OK,
            Err(err) => {
                eprintln!("{err}");
                EXIT_ERROR
            }
        },
    }
}
