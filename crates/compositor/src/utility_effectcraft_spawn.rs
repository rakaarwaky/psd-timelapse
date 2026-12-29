//! EffectCraft CLI spawn helper and the shared "not found on PATH" message.
//!
//! Single source of truth for spawning `effectcraft-cli` and mapping the
//! `NotFound` error, so the install hint stays identical across every
//! call site (compositor session, job render, and the CLI debug verb).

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
