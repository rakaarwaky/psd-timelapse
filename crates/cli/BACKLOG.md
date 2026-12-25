# BACKLOG — CLI

DESIGN: [DESIGN.md](DESIGN.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
Last Updated: 2026-12-18

## Progress Overview

All six CLI surface design requirements (DS-CLI-001..006) are implemented in `crates/cli/` (`psd-cli`). The binary entrypoint `root_cli_main_entry.rs` routes to four surface handlers; init and debug delegate to aggregates, while job submission does not execute the pipeline. Risk: no end-to-end MP4 acceptance evidence; job execution remains outstanding.

## Backlog Status

### DS-CLI-001: Command routing and surface dispatch

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | `root_cli_main_entry.rs` is a thin dispatcher: it routes process args to `psd_cli::surface_*_command::run_*` handlers and converts their returned code into `std::process::ExitCode`; no duplicated handler logic remains in the entrypoint. |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-18 |

### DS-CLI-002: Surface handler contract

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | All four handlers follow the `fn run_*(args: &[String]) -> i32` signature; debug handlers also create directories and read generated artifacts. |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-18 |

### DS-CLI-003: Exit codes

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | Success returns 0; usage and runtime errors return 1; process exit code is `std::process::ExitCode::from(u8)`. |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-18 |

### DS-CLI-004: Error message format

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | `usage error:`, `job error:`, and `debug [stage] error:` prefixes are emitted to stderr; `CliError` variants carry `thiserror` `Display` messages. |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-18 |

### DS-CLI-005: Structured output format

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | Job run/list/status/cancel and debug manifest path outputs match the DS-CLI-005 table; structured job and debug results are rendered via `println!` (stdout) and errors via `eprintln!` (stderr) per DS-CLI-002 (DF-006). |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-25 |

### DS-CLI-006: Help text

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | `surface_help_command.rs` and `print_usage` in `root_cli_main_entry.rs` emit the usage header and four-command list to stderr; `help` exits 0. |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-18 |

## Reference

| Artifact     | Purpose                                    | Link |
|--------------|--------------------------------------------|------|
| PRD          | Business goals and scope                   | [PRD.md](../../PRD.md) |
| Design       | Visual and interaction contract for the CLI surface | [DESIGN.md](DESIGN.md) |
| Roadmap      | Timeline, phasing, and dependencies        | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra   | [ARCHITECTURE.md](../../ARCHITECTURE.md) |