//! Machine-readable diagnostics formatting for the local CLI surface.

use crate::taxonomy_cli_error::CliError;
use crate::taxonomy_cli_vo::{CliErrorDetailVO, CliErrorEnvelope};

/// Render CLI failures as the shared JSON error envelope for machine consumers.
#[derive(Debug, Default, Clone, Copy)]
pub struct DiagnosticsCommand;

impl DiagnosticsCommand {
    /// Construct a new `DiagnosticsCommand`.
    #[must_use]
    pub const fn new() -> Self {
        Self
    }

    /// Return whether one invocation asked for machine-readable output.
    ///
    /// Scans tokens *before* `--` so a `-j` used as another flag's value
    /// (e.g. `render -o -j.psd`) does not flip JSON mode on. Post-parse,
    /// callers use clap's `cli.json` (one source of truth).
    ///
    /// JSON mode is opt-in through `-j`/`--json` and implicit for every `job`
    /// subcommand, which already print JSON.
    #[must_use]
    pub fn json_mode_requested(&self, argv: &[String]) -> bool {
        let pre_double_dash: Vec<&String> =
            argv.iter().take_while(|arg| arg.as_str() != "--").collect();
        if pre_double_dash
            .iter()
            .any(|arg| arg.as_str() == "-j" || arg.as_str() == "--json")
        {
            return true;
        }
        argv.first().is_some_and(|cmd| cmd == "job")
    }

    /// Build the deterministic error envelope for one CLI failure.
    #[must_use]
    pub fn error_envelope(&self, err: &CliError) -> CliErrorEnvelope {
        let code = err.code_str().to_owned();
        let message = err.clean_message();
        let stage = err.stage_str().map(ToOwned::to_owned);
        CliErrorEnvelope {
            ok: false,
            error: CliErrorDetailVO {
                code,
                message,
                stage,
            },
        }
    }

    /// Return the error code and message as plain strings for human display.
    #[must_use]
    pub fn error_fields(&self, err: &CliError) -> (String, String) {
        (err.code_str().to_owned(), err.clean_message())
    }

    /// Print one failure envelope to stdout, the machine-readable channel.
    ///
    /// Serialisation failure is logged rather than swallowed silently.
    pub fn print_error_envelope(&self, err: &CliError) {
        let envelope = self.error_envelope(err);
        match serde_json::to_string_pretty(&envelope) {
            Ok(rendered) => println!("{rendered}"),
            Err(serr) => {
                tracing::error!("error-envelope-serialise-failed: {serr}");
                println!("{}", err.prose_line());
            }
        }
    }
}
