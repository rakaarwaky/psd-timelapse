# BACKLOG — CLI Surface

DESIGN: [DESIGN.md](DESIGN.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-12-11

## Progress Overview

State: Done — The CLI is a passive surface over the System, Animator, Compositor, Renderer, and Scripting aggregates, plus local account management (`account create|list|delete`). All seven design-requirement IDs declared in DESIGN.md (DS-CLI-001 through DS-CLI-007) are implemented and verified. Nothing open in this module.

## Backlog Status

### DS-CLI-001: Entry-point and dispatch contract

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `modules/root_cli_main_entry.py` dispatch table + `_cmd_*` handlers + `USAGE` block; `modules/cli/tests/unit_cli_entrypoint.py` covers all paths |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-11 |

### DS-CLI-002: Flag parsing and precedence

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `_cmd_render`, `_cmd_job`, `_cmd_debug`, `_cmd_account`, `_cmd_init`, `_take_config_path`, `_extract_id` implement each flag; precedence flag > env tested |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-11 |

### DS-CLI-003: Result envelope and exit codes

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `DiagnosticsCommand.error_envelope`, `CliErrorCode`, `SystemCommand.run_*` return codes, `surface_cli_interactive_command._report_error` |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-11 |

### DS-CLI-004: Error taxonomy and remediation

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `modules/shared/src/cli/taxonomy_cli_vo.py` `CliErrorCode`; `surface_cli_diagnostics_command._describe`; `_REMEDIATION_HINTS` in interactive command |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-11 |

### DS-CLI-005: Interactive studio shell

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `surface_cli_interactive_command.InteractiveStudio`, `SessionState`, `_render_banner`, `_path_matches`, `_REMEDIATION_HINTS` |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-11 |

### DS-CLI-006: Per-PSD output layout

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `SystemCommand.run_init`, `SystemCommand.run_start` output-path resolution, studio `_ask_optional_output`; documented in studio help text |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-11 |

### DS-CLI-007: Job queueing

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `SystemOrchestrator.start_render` queues behind an active run; `_drain_queue` on terminal publish; `SystemCommand.run_start` returns job ID immediately with optional `--wait`; `run_job_list`, `run_status`, `run_cancel` expose queued and active jobs |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-12-11 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
