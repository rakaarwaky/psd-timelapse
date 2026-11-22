# BACKLOG — CLI Surface

DESIGN: [DESIGN.md](DESIGN.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
Last Updated: 2026-11-17

## Progress Overview

The CLI is a passive surface over the System, Animator, Compositor, Renderer, and Scripting aggregates. All six design-requirement IDs declared in DESIGN.md (DS-CLI-001 through DS-CLI-006) are implemented and verified. `pytest modules/cli -q` → 89 passed at `898bb94` (2026-09-18). Nothing open in this module.

## Backlog Status

### DS-CLI-001: Entry-point and dispatch contract

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `modules/root_cli_main_entry.py` dispatch table + `_cmd_*` handlers + `USAGE` block; `modules/cli/tests/unit_cli_entrypoint.py` covers all paths |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-11-17                                  |

### DS-CLI-002: Flag parsing and precedence

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `_cmd_render`, `_cmd_inspect`, `_cmd_manifest`, `_cmd_debug`, `_take_config_path` implement each flag; precedence flag > env tested |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-11-17                                  |

### DS-CLI-003: Result envelope and exit codes

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `DiagnosticsCommand.error_envelope`, `CliErrorCode`, `SystemCommand.run_*` return codes, `surface_cli_interactive_command._report_error` |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-11-17                                  |

### DS-CLI-004: Error taxonomy and remediation

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `modules/shared/src/cli/taxonomy_cli_vo.py` `CliErrorCode`; `surface_cli_diagnostics_command._describe`; `_REMEDIATION_HINTS` in interactive command |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-11-17                                  |

### DS-CLI-005: Interactive studio shell

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `surface_cli_interactive_command.InteractiveStudio`, `SessionState`, `_render_banner`, `_path_matches`, `_REMEDIATION_HINTS` |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-11-17                                  |

### DS-CLI-006: Per-PSD output layout

| Aspect       | Detail                                      |
|--------------|---------------------------------------------|
| State        | Done                                        |
| Done         | `SystemCommand.run_init`, `run_render` output-path resolution, studio `_ask_optional_output`; documented in studio help text |
| In Progress  | None                                        |
| Risk         | None                                        |
| Updated      | 2026-11-17                                  |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals and scope | [PRD.md](../../PRD.md) |
| FRD | Functional requirement specification | [FRD.md](FRD.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
