//! `psd-cli` — CLI surface library for PSD Timelapse.
//!
//! Exposes all surface commands for reuse by tests; the binary
//! entrypoint is `root_cli_main_entry.rs` (AES101 documented exception).

#![forbid(unsafe_code)]

pub mod contract_cli_dependency_aggregate;
pub mod root_cli_container;
pub mod surface_debug_command;
pub mod surface_help_command;
pub mod surface_init_command;
pub mod surface_job_command;
pub mod taxonomy_cli_error;
pub mod utility_cli_flag_value;

pub use contract_cli_dependency_aggregate::CliDependencyAggregate;
pub use root_cli_container::CliContainer;
pub use taxonomy_cli_error::CliError;
