//! L3 CLI surface member for `psd-timelapse`.
//!
//! Provides the local command-line and interactive studio surface over
//! `psd-system`, `psd-scripting`, `psd-animator`, `psd-debug`,
//! `psd-compositor`, `psd-render`, and `psd-shared`, plus the `psd-timelapse`
//! binary entrypoint.

#![forbid(unsafe_code)]

pub mod root_cli_container;
pub mod surface_cli_animator_command;
pub mod surface_cli_debug_command;
pub mod surface_cli_diagnostics_command;
pub mod surface_cli_interactive_command;
pub mod surface_cli_scripting_command;
pub mod surface_cli_system_command;
pub mod taxonomy_cli_error;
pub mod taxonomy_cli_vo;

pub use root_cli_container::CliContainer;
pub use surface_cli_animator_command::AnimatorCommand;
pub use surface_cli_debug_command::DebugCommand;
pub use surface_cli_diagnostics_command::DiagnosticsCommand;
pub use surface_cli_interactive_command::{
    InteractiveStudio, SessionState, SystemCommandFactory, path_matches, remediation_hint,
    render_banner, render_progress_frame,
};
pub use surface_cli_scripting_command::ScriptingCommand;
pub use surface_cli_system_command::SystemCommand;
pub use taxonomy_cli_error::CliError;
pub use taxonomy_cli_vo::{CliErrorCode, CliErrorDetailVO, CliErrorEnvelope, CliRenderOptions};
