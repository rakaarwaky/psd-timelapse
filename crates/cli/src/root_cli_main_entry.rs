//! `psd-cli` — Binary entrypoint for the PSD Timelapse CLI.
//!
//! Root layer: bootstrap only — parse process args, route to the
//! surface command handler, exit with the returned code.
//! No business logic, no I/O beyond process args and exit status.

use std::process::ExitCode;

use crate::surface_job_command::run_job;

/// Parse process args and dispatch to the matching surface.
#[must_use]
pub fn run() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();

    if args.is_empty() {
        print_usage();
        return ExitCode::from(1);
    }

    match args[0].as_str() {
        "job" => ExitCode::from(run_job(&args[1..]) as u8),
        "help" | "--help" | "-h" => {
            print_usage();
            ExitCode::from(0)
        }
        unknown => {
            eprintln!("unknown command: {unknown}\n");
            print_usage();
            ExitCode::from(1)
        }
    }
}

fn print_usage() {
    eprintln!(
        "usage: psd-timelapse <command> [options]\n\n\
         commands:\n\
           job <run|list|status|cancel>  job management\n\
           help                          show this help\n"
    );
}
