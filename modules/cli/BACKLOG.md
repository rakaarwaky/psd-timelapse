# BACKLOG — CLI Surface

DESIGN: [DESIGN.md](DESIGN.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
AES rules: [RULES_AES.md](../../.agents/rules/RULES_AES.md)
State: Done
Last Updated: 2026-11-17

## Progress Overview

The CLI is a passive surface over the System, Animator, Compositor, Renderer, and Scripting aggregates. All six design-requirement IDs declared in DESIGN.md (DS-CLI-001 through DS-CLI-006) are implemented and verified. `pytest modules/cli -q` → 89 passed at `898bb94` (2026-09-18). Nothing open in this module.

## Backlog Status

### DS-CLI-001

| ID | DESIGN Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|------------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-CLI-001 | DESIGN.md | Entry-point and dispatch contract: classic commands, unknown-command handling, help flag, no-args-to-studio, extra-positional rejection, compatibility aliases (`system`, `scripting`, `animator`, `compositor`) | P1 | Done | `modules/root_cli_main_entry.py` dispatch table + `_cmd_*` handlers + `USAGE` block; `modules/cli/tests/unit_cli_entrypoint.py` covers all paths | @raka | DS-CLI-003 | 2026-11-17 |

### DS-CLI-002

| ID | DESIGN Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|------------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-CLI-002 | DESIGN.md | Flag parsing and precedence: `-o`, `-l`/`-c`/`-g`, `-s`, `-f`, `--config`/`$PSD_TIMELAPSE_CONFIG`, `-j`, unknown-flag rejection | P1 | Done | `_cmd_render`, `_cmd_inspect`, `_cmd_manifest`, `_cmd_debug`, `_take_config_path` implement each flag; precedence flag > env tested | @raka | DS-CLI-001 | 2026-11-17 |

### DS-CLI-003

| ID | DESIGN Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|------------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-CLI-003 | DESIGN.md | Result envelope and exit codes: success `0`, render-failed `1`, usage/validation `2`, controller failure via `DiagnosticsCommand`, generic `execution-failed`, interactive error reporting | P1 | Done | `DiagnosticsCommand.error_envelope`, `CliErrorCode`, `SystemCommand.run_*` return codes, `surface_cli_interactive_command._report_error` | @raka | DS-CLI-004 | 2026-11-17 |

### DS-CLI-004

| ID | DESIGN Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|------------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-CLI-004 | DESIGN.md | Error taxonomy and remediation: `usage-error`, `unknown-command`, `missing-file`, `validation-failed`, `execution-failed`, `ACTIVE_JOB_CONFLICT`; studio hint map | P1 | Done | `modules/shared/src/cli/taxonomy_cli_vo.py` `CliErrorCode`; `surface_cli_diagnostics_command._describe`; `_REMEDIATION_HINTS` in interactive command | @raka | DS-CLI-003 | 2026-11-17 |

### DS-CLI-005

| ID | DESIGN Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|------------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-CLI-005 | DESIGN.md | Interactive studio shell: banner, seven-row menu, session state, rich progress bar, readline path completion, error display, cancellation words | P1 | Done | `surface_cli_interactive_command.InteractiveStudio`, `SessionState`, `_render_banner`, `_path_matches`, `_REMEDIATION_HINTS` | @raka | DS-CLI-001 | 2026-11-17 |

### DS-CLI-006

| ID | DESIGN Ref | Work Item | Priority | State | Actual Condition | Owner | Dependencies | Updated |
|----|------------|-----------|----------|-------|------------------|-------|--------------|---------|
| DS-CLI-006 | DESIGN.md | Per-PSD output layout: XDG root `~/.local/share/psd-timelapse/`, per-PSD subdir, manifest/log/video paths, `-o` override, `init` workspace symlink | P1 | Done | `SystemCommand.run_init`, `run_render` output-path resolution, studio `_ask_optional_output`; documented in studio help text | @raka | DS-CLI-003 | 2026-11-17 |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD.md | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| ROADMAP.md | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| FRD.md | Functional requirements and interface contracts | [FRD.md](FRD.md) |
| ARCHITECTURE.md | System boundaries, tech stack, and infrastructure | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
| BACKLOG.md | Task tracking, epics, and implementation status | [BACKLOG.md](BACKLOG.md) |
| DESIGN.md | Visual and interaction contract | [DESIGN.md](DESIGN.md) |
