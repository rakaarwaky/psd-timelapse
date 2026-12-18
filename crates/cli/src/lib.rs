//! `psd-cli` — CLI surface library for PSD Timelapse.
//!
//! Exposes the surface job command for reuse by tests; the binary
//! entrypoint is `root_cli_main_entry.rs` (AES101 documented exception).
//!
//! The `init` and `debug` subcommand logic lives inline in
//! `root_cli_main_entry.rs` (AES101 documented exception).

#![forbid(unsafe_code)]

pub mod surface_job_command;
pub mod surface_help_command;
pub mod taxonomy_cli_error;
