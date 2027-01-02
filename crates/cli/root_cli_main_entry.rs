//! `psd-cli` — Binary entrypoint for the PSD Timelapse CLI (AES101 documented exception).
//!
//! Root layer: bootstrap only — build the CLI composition root once, parse
//! process args, route to the surface command handlers in the `psd-cli`
//! library, exit with the returned code. No business logic, no I/O beyond
//! process args and exit status.

use psd_cli::{
    CliContainer, surface_debug_command::run_debug, surface_help_command::run_help,
    surface_init_command::run_init, surface_job_command::run_job,
};
use psd_tui::{root_tui_container::TuiContainer, surface_tui_command::run_tui_command};

fn main() -> std::process::ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();

    if args.is_empty() {
        let _ = run_help();
        return std::process::ExitCode::from(1);
    }

    // One composition root per invocation; surfaces consume aggregates only
    // (ARCH-S1-001). `version`/`help` need no wiring.
    let code = match args[0].as_str() {
        "job" | "init" | "debug" => {
            let dependencies = CliContainer::new().dependencies();
            match args[0].as_str() {
                "job" => run_job(&args[1..], &dependencies),
                "init" => run_init(&args[1..], &dependencies),
                _ => run_debug(&args[1..], &dependencies),
            }
        }
        "tui" => {
            let container = TuiContainer::new();
            run_tui_command(&args[1..], container.dependencies())
        }
        "help" | "--help" | "-h" => run_help(),
        "version" | "--version" | "-V" => {
            // Data goes to stdout (DS-CLI-002, BE-S1-001).
            println!("psd-timelapse {}", env!("CARGO_PKG_VERSION"));
            0
        }
        unknown => {
            eprintln!("unknown command: {unknown}\n");
            let _ = run_help();
            1
        }
    };
    std::process::ExitCode::from(code as u8)
}
