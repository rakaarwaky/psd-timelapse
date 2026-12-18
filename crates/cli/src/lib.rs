//! `psd-cli` — Command-line surface for PSD Timelapse.
//!
//! AES 7-layer crate exposing the terminal surface:
//! - `surface_job_command` — job run/list/status/cancel command frontend
//! - `root_cli_main_entry` — binary entrypoint + dispatch
//! - `taxonomy_cli_error` — CLI error taxonomy

#![forbid(unsafe_code)]

pub mod root_cli_main_entry;
pub mod surface_job_command;
pub mod taxonomy_cli_error;
