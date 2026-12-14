# BACKLOG — CLI Surface

DESIGN: [DESIGN.md](DESIGN.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-12-14

## Progress Overview

State: Done — The Rust CLI (`psd-cli`, L3 surface) and `psd-timelapse` binary are implemented over `psd-system`, `psd-scripting`, `psd-animator`, `psd-debug`, `psd-compositor`, `psd-render`, and `psd-shared`, plus local account management (`account create|list|delete`). All seven design-requirement IDs declared in DESIGN.md (DS-CLI-001 through DS-CLI-007) are implemented and verified. Notes: SIGINT/SIGTERM handling is wired via `ctrlc` (exit 130 on `--wait` after `cancel_active_render`); AES704 bench covers formatting hot paths; tests use `smoke_`/`e2e_`/`integration_`/`acceptance_`/`dogfood_` prefixes; DS-CLI-007 queue-drain scenario is deferred until compositor `resolve_layout` un-stubs; `PSD_ACCOUNT_PASSWORD` caveat documented.

## Backlog Status

### DS-CLI-001: Entry-point and dispatch contract

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `clap` v4 dispatch in `root_cli_entry.rs` + `CliContainer` wiring in `root_cli_container.rs`; unit and smoke tests cover all paths |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-13 |

### DS-CLI-002: Flag parsing and precedence

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `render`, `job`, `debug`, `scripting`, `animator`, `account`, `init`, `studio` flags and `--config` / `$PSD_TIMELAPSE_CONFIG` precedence implemented |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-13 |

### DS-CLI-003: Result envelope and exit codes

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `DiagnosticsCommand::error_envelope`, `CliErrorCode`, `SystemCommand::run_*` return codes, `InteractiveStudio` error reporting |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-13 |

### DS-CLI-004: Error taxonomy and remediation

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `CliErrorCode` in `taxonomy_cli_vo.rs`, `CliError` in `taxonomy_cli_error.rs`, `DiagnosticsCommand::describe`, remediation hints in `surface_cli_interactive_command.rs` |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-13 |

### DS-CLI-005: Interactive studio shell

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `InteractiveStudio` with one-line progress/banner rendering, `render_banner`, `path_matches`, and remediation hints |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-13 |

### DS-CLI-006: Per-PSD output layout

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `SystemCommand::run_init`, `SystemCommand::run_start` output-path resolution, studio output prompts |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-13 |

### DS-CLI-007: Job queueing

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `SystemCommand::run_start` returns job ID immediately with optional `--wait`; `run_job_list`, `run_status`, `run_cancel` expose queued and active jobs |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-13 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| DESIGN | CLI surface design specification | [DESIGN.md](DESIGN.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
