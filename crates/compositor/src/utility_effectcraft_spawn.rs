//! EffectCraft CLI spawn helper and the shared "not found on PATH" message.
//!
//! Single source of truth for spawning `effectcraft-cli` and mapping the
//! `NotFound` error, so the install hint stays identical across every
//! call site (compositor setup, runner, and the EffectCraft session).

use crate::taxonomy_compositor_error::CompositorDomainError;
use std::process::{Child, Command};

/// The `effectcraft-cli` executable name.
pub const EFFECTCRAFT_CLI: &str = "effectcraft-cli";

/// User-facing message when `effectcraft-cli` is not on `PATH`.
///
/// Shared by every spawn site so the install hint can't drift.
pub const EFFECTCRAFT_CLI_NOT_FOUND: &str =
    "effectcraft-cli not found on PATH; install EffectCraft CLI or add it to PATH";

/// Spawn a configured EffectCraft command while preserving its arguments and
/// standard streams. Callers choose the executable to support render test seams.
/// A missing executable receives the shared installation hint.
///
/// # Errors
///
/// Returns the operating system error when the process cannot be started.
pub fn spawn_effectcraft(command: &mut Command) -> std::io::Result<Child> {
    command.spawn().map_err(|error| {
        if error.kind() == std::io::ErrorKind::NotFound {
            std::io::Error::new(error.kind(), EFFECTCRAFT_CLI_NOT_FOUND)
        } else {
            error
        }
    })
}

/// Spawn `effectcraft-cli` with `args`, capture stdout/stderr, run to
/// completion, and parse the JSON stdout (empty stdout is `Value::Null`).
///
/// `NotFound` maps to the shared install-hint [`EFFECTCRAFT_CLI_NOT_FOUND`];
/// any other spawn error maps to a `Validation` error. A non-zero exit maps
/// to `Validation` with the stderr attached.
pub fn spawn_effectcraft_json(args: &[&str]) -> Result<serde_json::Value, CompositorDomainError> {
    let output = spawn_effectcraft(
        Command::new(EFFECTCRAFT_CLI)
            .args(args)
            .stdin(std::process::Stdio::null())
            .stdout(std::process::Stdio::piped())
            .stderr(std::process::Stdio::piped()),
    )
    .map_err(spawn_error)?
    .wait_with_output()
    .map_err(spawn_error)?;
    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        let cmd_label = args.iter().take(2).copied().collect::<Vec<_>>().join(" ");
        return Err(CompositorDomainError::Validation(format!(
            "effectcraft-cli ({cmd_label}) failed: {stderr}"
        )));
    }
    let stdout = String::from_utf8_lossy(&output.stdout);
    let trimmed = stdout.trim();
    if trimmed.is_empty() {
        return Ok(serde_json::Value::Null);
    }
    serde_json::from_str(trimmed).map_err(|e| {
        CompositorDomainError::Validation(format!(
            "Failed to parse effectcraft-cli JSON output: {e}; stdout: {trimmed}"
        ))
    })
}

/// Spawn `effectcraft-cli` with `args` and wait for it to exit, returning
/// the exit status. `NotFound` maps to the shared install-hint message.
pub fn spawn_effectcraft_status(
    args: &[&str],
) -> Result<std::process::ExitStatus, CompositorDomainError> {
    spawn_effectcraft(
        Command::new(EFFECTCRAFT_CLI)
            .args(args)
            .stdout(std::process::Stdio::null())
            .stderr(std::process::Stdio::null()),
    )
    .map_err(spawn_error)?
    .wait()
    .map_err(spawn_error)
}

/// Map a spawn `io::Error` to the crate's domain error, using the shared
/// install-hint for `NotFound` and a generic spawn failure otherwise.
fn spawn_error(e: std::io::Error) -> CompositorDomainError {
    if e.kind() == std::io::ErrorKind::NotFound {
        CompositorDomainError::Io(EFFECTCRAFT_CLI_NOT_FOUND.to_owned())
    } else {
        CompositorDomainError::Validation(format!("Failed to spawn effectcraft-cli: {e}"))
    }
}
