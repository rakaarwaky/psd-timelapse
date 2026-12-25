# BACKLOG — TUI

DESIGN: [DESIGN.md](DESIGN.md)
Architecture: [ARCHITECTURE.md](../../ARCHITECTURE.md)
Last Updated: 2026-12-25

## Progress Overview

`crates/tui/` (`psd-tui`) ships the interactive surface behind `psd-timelapse tui`: a ratatui screen over the job, pipeline, and workspace aggregates, wired at L3 by `root_tui_container` and reached from the CLI entry point. The pure half (state, keys, report folding, drawing) has unit and `TestBackend` coverage; the effects half (event loop, worker threads, aggregate calls) is exercised only through those seams, because CI has no TTY. Risk: `ratatui` and `crossterm` are new workspace dependencies, and the checked-in `Cargo.lock` predates them until `cargo` resolves the workspace on the next build.

Verification status: the sources and tests below are written and were reviewed statically, but nothing has been compiled — the authoring environment had no Rust toolchain, so the first `cargo test -p psd-tui` (which also refreshes `Cargo.lock`) is the outstanding acceptance step.

## Backlog Status

### DS-TUI-001: Layer shape and dependency seam

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | `psd-tui` is a flat surface member: `taxonomy_tui_*`, `utility_tui_*`, one `contract_*_aggregate` (the dependency bundle), `surface_*` screens/effects, and `root_tui_container`. The surface imports contract aggregates only; no container, orchestrator, or capability is named outside the root. |
| In Progress  | None |
| Risk         | The compositor handle is `Option`: when the composition root cannot wire `prepare_scene`, the stage reports "compositor aggregate is not wired in this build" instead of failing the launch. |
| Updated      | 2026-12-25 |

### DS-TUI-002: Command surface and exit codes

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | `run_tui_command` accepts no arguments, prints `TUI_USAGE` for `--help`, rejects any other argument with `usage error:`, guards the TTY requirement, and returns 0/1. `crates/root_cli_main_entry.rs` routes `tui` through `TuiContainer`. |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-25 |

### DS-TUI-003: Tabs and global navigation

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | `TuiTab` carries the four screens, their `1`..`4` keys, and the `Tab`/`Shift-Tab` cycle; `?` opens Help and remembers the previous tab; `q`/`Ctrl-C` quit. |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-25 |

### DS-TUI-004: Jobs tab

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | The list renders glyph, short id, status word, percent, and file name; the detail pane shows the full id, both paths, the stage, the `█░` bar, and one next-step line. `merge_job_rows` keeps telemetry across refreshes and clamps the selection. |
| In Progress  | None |
| Risk         | Only the selected job is polled for `percent`/`stage`; other running jobs show stale telemetry until they are selected. |
| Updated      | 2026-12-25 |

### DS-TUI-005: Pipeline tab

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | Three rows run the same verbs as the debug commands, on a worker thread, reporting each row as it finishes. `e` edits the PSD path, `t` toggles the transport, `Enter` starts the run. A failing stage stops the run. |
| In Progress  | None |
| Risk         | The run needs `effectcraft-cli` on `PATH` for the compositor stage; without it the stage fails with the transport error. |
| Updated      | 2026-12-25 |

### DS-TUI-006: Workspace tab

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | Root, `.gitignore` check, `.psd` link check (with the symlink target), and the `i`/`Enter` action that runs both `init` operations and refreshes the checks. |
| In Progress  | None |
| Risk         | The checks read the process working directory, so launching from another directory shows that directory's state. |
| Updated      | 2026-12-25 |

### DS-TUI-007: Dialogs

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | New job, Render, Cancel, and Quit dialogs are state variants; each is drawn over a cleared rectangle, confirmed with `Enter`/`y`, and dismissed with `Esc`. A rejected PSD reopens the New job dialog with the aggregate error. |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-25 |

### DS-TUI-008: Pure key handling

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | `handle_key` maps keys to state changes plus one `TuiIntent`, ignores non-press events, and performs no I/O. `execute_intent` is the only effect entry point. |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-25 |

### DS-TUI-009: Screen layout

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | Five vertical chunks (header, tabs, body, hints, status), 78×22 minimum with an explanatory too-small screen, and centred dialogs. `TestBackend` tests assert on whole frames. |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-25 |

### DS-TUI-010: Background work and refresh cadence

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | One worker at a time, a 200 ms tick that drains reports, a 2 s auto-refresh, and a restore guard that returns the terminal on every exit path. |
| In Progress  | None |
| Risk         | Quitting during a render stops the worker with the process; the dialog says so. |
| Updated      | 2026-12-25 |

### DS-TUI-011: Accessibility and colour

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | `NO_COLOR` resolves through one `paint` helper; every status carries a glyph and a word; the Help tab lists the full key map and the CLI equivalents. |
| In Progress  | None |
| Risk         | A full-screen TUI has no screen-reader tree; the Help tab points at the CLI equivalents instead. |
| Updated      | 2026-12-25 |

### DS-TUI-012: Destructive-action policy

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | Render accepts only queued jobs while idle; cancel accepts only queued/running jobs behind a confirm; quit is confirmed while a worker runs; every refusal names the reason and the next key. |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-25 |

### DS-TUI-013: Help tab

| Aspect       | Detail |
|--------------|--------|
| State        | Done |
| Done         | Key map, CLI equivalents, accessibility note, and the active workspace root. |
| In Progress  | None |
| Risk         | None |
| Updated      | 2026-12-25 |

## Reference

| Artifact     | Purpose                                    | Link |
|--------------|--------------------------------------------|------|
| PRD          | Business goals and scope                   | [PRD.md](../../PRD.md) |
| Design       | Visual and interaction contract for the TUI surface | [DESIGN.md](DESIGN.md) |
| Roadmap      | Timeline, phasing, and dependencies        | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra   | [ARCHITECTURE.md](../../ARCHITECTURE.md) |
